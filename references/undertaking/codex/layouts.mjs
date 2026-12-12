// Reproduce the six design studies with Node alone, from the checkout root.
//   out=$(mktemp -d)
//   node references/undertaking/codex/layouts.mjs "$out"
// The six P6 files contain native 160 by 144 RGB pixels. Compare their decoded
// RGB values with the adjacent PNGs. No ROM, emulator or host font is needed.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {plate, plates} from '../../../mine/campaign/art/vignettes.mjs';
import {actors} from '../../../mine/campaign/mine/actors.mjs';
import {overview} from '../../../mine/campaign/mine/overview.mjs';
import {atlas, background, bgr, decode, foreground} from '../../../mine/campaign/mine/press.mjs';
import {stamp} from '../../../mine/campaign/mine/stamps.mjs';
import {rider} from '../../../mine/house/art/rider.mjs';

assert(process.argv.length === 3 && process.argv[2], 'Usage: node layouts.mjs OUTPUT_DIRECTORY');
const out = resolve(process.argv[2]);
mkdirSync(out, {recursive: true});
const mine = fileURLToPath(new URL('../../../mine/', import.meta.url));
const source = path => readFileSync(join(mine, path), 'utf8');

function table(text, key, size) {
  const body = text.split(key + ' = {')[1]?.split('};')[0];
  assert(body, 'Missing C array ' + key);
  const data = body.match(/0x[0-9a-f]+|\d+/gi).map(Number);
  assert.equal(data.length, size, key);
  return data;
}

// The House exporter derives its proportional lettering from assets/glyphs.txt
// and its own lowercase cuts. Generate a fresh copy outside the build tree.
function faceHeader() {
  const temp = mkdtempSync(join(out, '.lettering-'));
  try {
    execFileSync(process.execPath, ['house/art/export.mjs', temp], {cwd: mine});
    return readFileSync(join(temp, 'face.h'), 'utf8');
  } finally {
    rmSync(temp, {recursive: true});
  }
}

const face = faceHeader();
const paper = table(face, 'house_brass[4]', 4);
const advance = table(face, 'advance[]', 93);
const glyphs = table(face, 'face[][8][8]', advance.length * 64);
const screen = source('house/screen.c');
const pointer = decode(table(screen, 'marks[]', 32).slice(16));
const enamel = table(screen, 'enamel[]', 4);
const train = source('campaign/crossing.inc');
const coaches = table(train, 'passage_train[480]', 480);
const trainInks = table(train, 'passage_train_inks[30]', 30);
const trainPalettes = table(train, 'passage_palettes[20]', 20);

// Use the campaign recuts. The stock sheet shares names with these sprites.
const icons = new Map();
const cuts = overview(source('src/art_assets.c'));
for (const [, bytes, id] of cuts.matchAll(/((?:0x[0-9a-f]{2},\s*){16})\/\* (\w+) \*\//gi)) {
  icons.set(id, decode(bytes.match(/0x[0-9a-f]{2}/gi).map(Number)));
}
const scene = atlas(1008);
const bodies = actors(scene, 116);
const bg = background.map(ramp => ramp.map(bgr));
const fg = foreground.map(ramp => ramp.map(bgr));

function glyph(char) {
  const index = char.charCodeAt(0) - 32;
  const fallback = '?'.charCodeAt(0) - 32;
  // Slots without an authored glyph are filled with a question mark.
  assert(advance[index] && (index === fallback || glyphs.slice(index * 64, index * 64 + 8)
    .some((byte, y) => byte !== glyphs[fallback * 64 + y])), 'Unsupported glyph ' + char);
  return index;
}

function measure(text) {
  assert(text.length > 0 && text.length < 40, text);
  return [...text].reduce((width, c) => width + advance[glyph(c)], -1);
}

const W = 160, H = 144;
class Page {
  rgb = Buffer.alloc(W * H * 3);
  used = new Uint8Array(W * H);
  lines = new Uint8Array(H);
  palettes = new Set();
  objects = 0;

  constructor(art, heading, subheading, accent = 2) {
    assert(art.rows === 5 || art.rows === 10);
    assert.equal(art.image.length, W * art.rows * 8 * 3);
    assert.equal(art.palette.length, 32);
    assert.deepEqual(art.palette.slice(0, 4), paper);
    assert(art.tiles.length / 16 <= (art.rows === 5 ? 128 : 256));
    assert(art.patches.length <= 24);
    assert.equal(new Set(art.patches.map(([, x, y]) => y * 20 + x)).size, art.patches.length);
    this.rgb.fill(Buffer.from([0, 5, 10].map(bit => (paper[0] >> bit & 31) * 8)));
    art.image.copy(this.rgb);
    this.used.fill(1, 0, art.image.length / 3);
    this.heading(art.rows, heading);
    this.center(80, art.rows + 1, subheading, accent);
  }

  dot(x, y, color) {
    assert(Number.isInteger(x) && Number.isInteger(y) && x >= 0 && x < W && y >= 0 && y < H);
    assert(Number.isInteger(color) && color >= 0 && color <= 0x7fff);
    const pos = x + y * W;
    assert(!this.used[pos], 'Overlapping ink at ' + x + ',' + y);
    this.used[pos] = 1;
    for (let i = 0; i < 3; i++) this.rgb[pos * 3 + i] = (color >> (i * 5) & 31) * 8;
  }

  // Text positions use tile rows. The letters use the unrotated 8px cut.
  text(x, row, label, color = 3) {
    assert(x >= 0 && x + measure(label) <= 159 && row >= 0 && row < 18, label);
    for (const c of label) {
      const index = glyph(c);
      for (let y = 0; y < 8; y++) {
        const bits = glyphs[index * 64 + y];
        for (let i = 0; i < 8; i++) {
          if (bits & (128 >> i)) this.dot(x + i, row * 8 + y, paper[color]);
        }
      }
      x += advance[index];
    }
  }

  center(x, row, label, color) {
    this.text(Math.floor(x - measure(label) / 2), row, label, color);
  }

  heading(row, label) {
    const left = Math.floor((W - measure(label)) / 2);
    this.center(80, row, label, 2);
    for (let i = 2; i + 5 < left; i++) {
      const ink = paper[i > 4 && i < 10 ? 2 : 1];
      this.dot(i, row * 8 + 3, ink);
      this.dot(159 - i, row * 8 + 3, ink);
    }
    for (const x of [left - 4, 159 - (left - 4)]) {
      for (const [dx, dy] of [[-1, 3], [1, 3], [0, 2], [0, 4]]) {
        this.dot(x + dx, row * 8 + dy, paper[2]);
      }
    }
  }

  // Empty tiles need no OAM entry. A partly filled tile costs one entry
  // on every one of its eight scanlines, even when some rows are clear.
  object(x, y, pixels, ramp) {
    assert.equal(pixels.length, 64);
    assert.equal(ramp.length, 4);
    assert(x >= 0 && x + 8 <= W && y >= 0 && y + 8 <= H);
    if (!pixels.some(Boolean)) return;
    this.objects++;
    this.palettes.add(ramp.join(','));
    for (let i = 0; i < 8; i++) this.lines[y + i]++;
    pixels.forEach((value, i) => {
      if (value) this.dot(x + i % 8, y + (i >> 3), ramp[value]);
    });
  }

  icon(x, row, name, ink = 0) {
    assert(icons.has(name), name);
    this.object(x, row * 8, icons.get(name), ink === 'brass' ? paper : fg[ink]);
  }

  specimen(x, y, name, ink) {
    const body = bodies.find(entry => entry.name === name);
    const creature = body ? null : stamp(name);
    assert(body || creature, name);
    for (let i = 0; i < 9; i++) {
      const u = i % 3 * 8, v = Math.floor(i / 3) * 8;
      if (body) {
        // At 3x, equipment is printed with its floor. Decode authored
        // flips before applying the actor mask to remove rail and struts.
        const word = body.patterns[i];
        const tile = decode(scene.data[word & 2047], word);
        const pixels = tile.map((p, j) => body.mask[v + (j >> 3)][u + j % 8] === '1' ? p : 0);
        this.object(x + u, y + v, pixels, bg[(word >> 11) & 7]);
      } else {
        this.object(x + u, y + v, creature.read(u, v), fg[ink]);
      }
    }
  }

  menu(entries, selected, specimen, caption) {
    assert(entries.length <= 8 && entries[selected]);
    entries.forEach(([label, icon, ink], i) => {
      this.icon(13, i + 8, icon, ink);
      this.text(25, i + 8, label, i === selected ? 2 : 3);
    });
    this.object(3, 8 * (8 + selected), pointer, enamel);
    this.specimen(111, 74, specimen);
    this.center(123, 13, (selected + 1) + ' / ' + entries.length, 2);
    this.center(123, 14, caption);
  }

  trio(subjects) {
    subjects.forEach(([label, pose, ink, icon, smallInk], i) => {
      const mid = 27 + i * 53;
      this.specimen(mid - 12, 60, pose, ink);
      const x = mid - Math.floor((measure(label) + 10) / 2);
      this.icon(x, 11, icon, smallInk);
      this.text(x + 10, 11, label);
    });
  }

  links(first, second) {
    this.object(3, 15 * 8, pointer, enamel);
    this.text(14, 15, first, 2);
    this.text(14, 16, second);
  }

  save(name, expected, footer = 'A Open    B Back    Start Exit') {
    this.center(80, 17, footer, 2);
    const peak = Math.max(...this.lines);
    assert(this.objects <= 40 && peak <= 10 && this.palettes.size <= 8, name);
    assert.deepEqual([this.objects, peak], expected, name);
    assert(this.rgb.every(channel => channel % 8 === 0), 'Non-RGB555 pixel in ' + name);
    const header = Buffer.from('P6\n160 144\n255\n');
    writeFileSync(join(out, name + '.ppm'), Buffer.concat([header, this.rgb]));
    console.log(name, this.objects, 'objects,', peak, 'per line,', this.palettes.size, 'OBJ palettes');
  }
}

const banner = name => plate(plates.indexOf(name));

const index = new Page(banner('paper'), 'FIELD CODEX', 'Choose a chapter', 3);
index.menu([
  ['First shift', 'WORKER_R0', 4], ['Gauges', 'ICON_POWER', 'brass'],
  ['Mine works', 'DRILL_R0'], ['Freight', 'CART_LOAD_LOW'],
  ['Threats', 'ENEMY_R0', 3], ['Money', 'ICON_CASH', 'brass'],
  ['The House', 'ICON_CREW', 'brass'], ['Travel', 'TRUCK']
], 3, 'CART_G3', 'Follow ore');
index.save('01-index', [18, 5], 'A Open     B Title');

const freight = new Page(banner('rail'), 'FREIGHT', 'Field Codex   /   4 of 8', 3);
freight.menu([
  ['Ore route', 'ICON_ORE', 'brass'], ['Drill', 'DRILL_R0'],
  ['Cart', 'CART_LOAD_LOW'], ['Lift', 'LIFT_CARGO'],
  ['Crane', 'CRANE_LOAD'], ['Truck', 'TRUCK'],
  ['Ore grades', 'ORE_FOXFIRE', 2], ['Stalled loads', 'ICON_CLOCK', 'brass']
], 0, 'CAGE_ARMOURED_G3', 'To the lift');
freight.save('02-freight', [18, 4]);

const route = new Page(banner('rail'), 'ORE ROUTE', 'Freight   /   1 of 8');
route.trio([
  ['Cart', 'CART_G3', 0, 'CART_LOAD_HIGH', 5],
  ['Lift', 'CAGE_G3', 0, 'LIFT_CARGO', 0],
  ['Crane', 'CRANE_G3', 0, 'CRANE_LOAD', 0]
]);
route.center(53, 9, '>', 2);
route.center(106, 9, '>', 2);
route.text(5, 12, 'A cart takes ore to the lift.');
route.text(5, 13, 'The crane fills the truck.');
route.links('Truck sales', 'Stalled loads');
route.save('03-route', [31, 9]);

const threats = new Page(banner('cave'), 'THREATS', 'Field Codex   /   5 of 8');
threats.trio([
  ['Fungus', 'FUNGUS_0', 3, 'ENEMY_R0', 3],
  ['Vine', 'VINE_0', 2, 'VINE0', 2],
  ['Ooze', 'OOZE_0', 5, 'OOZE0', 5]
]);
threats.text(5, 12, 'The small marks match');
threats.text(5, 13, 'the mine at normal scale.');
threats.links('Reading the gauges', 'Breach reports');
threats.save('04-threats', [27, 9]);

const inez = new Page(rider(), 'INEZ SHAW', 'The House   /   Officers');
inez.text(5, 12, 'Retain an officer, then');
inez.text(5, 13, 'choose a post.');
inez.links('Officer posts', 'The House desk');
inez.save('05-inez', [1, 1]);

const travel = new Page(banner('express'), 'RAIL TRAVEL', 'Field Codex   /   Travel');
trainInks.forEach((ink, i) => {
  assert(ink >= 3 && ink <= 7);
  const palette = (ink - 3) * 4;
  travel.object(40 + i % 10 * 8, 60 + Math.floor(i / 10) * 8,
    decode(coaches.slice(i * 16, i * 16 + 16)), trainPalettes.slice(palette, palette + 4));
});
travel.text(5, 11, 'A shows the arrival shift.');
travel.text(5, 12, 'Your holdings keep working.');
travel.text(5, 13, 'B cancels the trip.');
travel.links('Off-site reports', 'Saint Orra');
travel.save('06-travel', [31, 10]);
