// Same link, two standard MBC5 headers. This second image exercises
// the no-save cartridge path in emulators without a RAM override.
import {readFileSync, writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const [source, destination] = process.argv.slice(2);
const image = readFileSync(source);
assert.equal(image.length, 1024 * 1024);
assert.deepEqual([...image.subarray(0x147, 0x14a)], [0x1b, 5, 2]);
image[0x147] = 0x19;
image[0x149] = 0;
image[0x14d] = image.subarray(0x134, 0x14d).reduce((s, x) => s - x - 1, 0) & 255;
image.writeUInt16BE(0, 0x14e);
image.writeUInt16BE(image.reduce((s, x) => s + x, 0) & 0xffff, 0x14e);
writeFileSync(destination, image);
