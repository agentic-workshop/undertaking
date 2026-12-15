// Same link, two standard MBC5 headers. This second image exercises
// the no-save cartridge path in emulators without a RAM override.
import {readFileSync, writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const args = process.argv.slice(2);
const [source, destination, edition] = args;
assert(args.length === 2 || (args.length === 3 && edition === '--hours'),
  'Usage: cartridge.mjs <source.gbc> <destination.gbc> [--hours]');
const banks = edition === '--hours' ? 128 : 64;
const romSize = edition === '--hours' ? 6 : 5;
const image = readFileSync(source);
assert.equal(image.length, banks * 0x4000);
assert.equal(image[0x143], 0xc0);
assert.deepEqual([...image.subarray(0x147, 0x14a)], [0x1b, romSize, 2]);
image[0x147] = 0x19;
image[0x149] = 0;
image[0x14d] = image.subarray(0x134, 0x14d).reduce((s, x) => s - x - 1, 0) & 255;
image.writeUInt16BE(0, 0x14e);
image.writeUInt16BE(image.reduce((s, x) => s + x, 0) & 0xffff, 0x14e);
writeFileSync(destination, image);
