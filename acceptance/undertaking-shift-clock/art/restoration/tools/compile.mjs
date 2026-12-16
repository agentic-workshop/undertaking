import {execFileSync} from 'node:child_process';
import {mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {closestPen, decode, fit, importRGB, luma, rgb555, tileAt, W, H, TW, TH} from './fit.mjs';

const [proof] = process.argv.slice(2);
if (!proof) throw Error('Usage: node compile.mjs output-directory');
const manifest = new URL('./plates.json', import.meta.url);
const src = JSON.parse(readFileSync(manifest, 'utf8'));
const plates = {};
mkdirSync(proof, {recursive: true});

const unavailable = (x,y) => x < 0 || x >= W || y < 0 || y >= H || (x >= 136 && y < 24);
const pos = (x,y) => W*y+x;
const inksAt = (fitted,x,y) => fitted.palettes[fitted.map[tileAt(x,y)]];
const colorAt = (fitted,x,y) => inksAt(fitted,x,y)[fitted.pixels[pos(x,y)]];

function blink(fitted, pixels, [left, leftY, right, rightY, up, down]) {
  // Keep both canthi stationary. Replace the aperture using nearby lid
  // shades and borrow the closed crease from the eye's own darkest ink.
  const middle = Math.round((left+right)/2), midY = Math.round((leftY+rightY)/2);
  const iris = [-2,-1,0,1,2].map(i => colorAt(fitted,middle+i,midY)).sort((a,b) => luma(a)-luma(b))[0];
  function skin(x,y,dy) {
    const swatches = [0,1,2].map(q => colorAt(fitted,x,Math.min(H-1, Math.max(0,y+dy*q))));
    return swatches.sort((a,b) => luma(a)-luma(b))[1];
  }
  for (let x = left; x <= right; x++) {
    const t = (x-left)/(right-left);
    const arch = Math.sin(t*Math.PI);
    const axis = leftY+(rightY-leftY)*t;
    const top = Math.ceil(axis-up*arch);
    const bottom = Math.floor(axis+down*arch);
    const crease = Math.round(axis+Math.max(1, down-1)*arch);
    const lid = skin(x,top-1,-1);
    const cheek = skin(x,bottom+1,1);
    for (let y = top; y <= bottom; y++) {
      if (unavailable(x,y)) throw Error('Blink overlaps reserved clock or screen edge');
      const blend = (y-top)/Math.max(1, bottom-top);
      let ink = lid.map((q,c) => q*(1-blend) + cheek[c]*blend);
      if (y === crease) ink = ink.map((q,c) => q*.22 + iris[c]*.78);
      pixels[pos(x,y)] = closestPen(fitted, ink, x, y);
    }
  }
}

function shimmer(fitted, pixels, [group, cx, cy, radius = 2, count = 2, step = 1], occupied) {
  const points = [];
  for (let y = cy-radius; y <= cy+radius; y++) for (let x = cx-radius; x <= cx+radius; x++) {
    const dist = (x-cx)**2 + (y-cy)**2;
    if (dist > radius**2 || unavailable(x,y)) continue;
    const tile = tileAt(x,y);
    if (occupied.has(tile) && occupied.get(tile) !== group) continue;
    const original = fitted.pixels[pos(x,y)], next = original+step;
    if (next < 0 || next > 3) continue;
    const palette = inksAt(fitted,x,y);
    const tone = luma(palette[original]);
    const delta = Math.abs(tone-luma(palette[next]));
    if (delta < 1 || delta > 13 || tone < 7) continue;
    const score = dist*1.45 + Math.abs(delta-4) - tone*.20;
    points.push({x,y,tile,next,score});
  }
  points.sort((a,b) => a.score-b.score);
  for (const {x,y,tile,next} of points.slice(0,count)) {
    occupied.set(tile,group);
    pixels[pos(x,y)] = next;
  }
}

function frameMap(fitted, settings) {
  const frames = new Map([1,2,4].map(mask => [mask, fitted.pixels.slice()]));
  const occupied = new Map();
  for (const eye of settings.blinks ?? []) blink(fitted, frames.get(1), eye);
  frames.get(1).forEach((p,i) => {
    if (p !== fitted.pixels[i]) occupied.set(tileAt(i%W, Math.floor(i/W)),1);
  });
  for (const glint of settings.glints ?? []) shimmer(fitted, frames.get(glint[0]), glint, occupied);
  return frames;
}

function compile(fitted, settings) {
  const tiles = [], map = [], patches = [];
  const cache = new Map();
  const frames = frameMap(fitted, settings);
  function pattern(pixels, tx, ty) {
    const bytes = [];
    for (let r = 0; r < 8; r++) {
      let low = 0, high = 0;
      for (let c = 0; c < 8; c++) {
        const ink = pixels[pos(tx*8+c, ty*8+r)];
        low = (low << 1) | (ink & 1);
        high = (high << 1) | (ink >> 1);
      }
      bytes.push(low,high);
    }
    const key = bytes.join(',');
    if (!cache.has(key)) {
      cache.set(key,tiles.length/16);
      tiles.push(...bytes);
    }
    return cache.get(key);
  }
  for (let y = 0; y < TH; y++) for (let x = 0; x < TW; x++) {
    map.push(pattern(fitted.pixels,x,y));
  }
  for (let y = 0; y < TH; y++) for (let x = 0; x < TW; x++) {
    const base = map[y*TW+x];
    for (const [mask,frame] of frames) {
      const alt = pattern(frame,x,y);
      if (base !== alt) patches.push([mask,x,y,base,alt]);
    }
  }
  const count = new Set(patches.map(([,x,y]) => y*TW+x)).size;
  if (tiles.length/16 > 216 || count > 24 || count !== patches.length || !count)
    throw Error(settings.name + ': ' + tiles.length/16 + ' patterns and ' + patches.length + ' patches in ' + count + ' slots');
  return {palette: fitted.palettes.flat().map(rgb555), map, attributes: fitted.map, tiles, patches, frames};
}

function png(path, rgb) {
  execFileSync('magick', ['-size', `${W}x${H}`, '-depth', '8', 'RGB:-', path], {input:rgb});
}
function packed(values) { return Buffer.from(values).toString('base64'); }

for (const settings of src) {
  const filename = new URL(settings.file, manifest);
  const image = importRGB(filename, settings.crop);
  const fitted = fit(image, settings);
  const plate = compile(fitted,settings);
  const base = decode(fitted);
  png(join(proof,`${settings.name}-source.png`),image);
  png(join(proof,`${settings.name}-0.png`),base);
  for (const [mask,frame] of plate.frames) png(join(proof,`${settings.name}-${mask}.png`),decode(fitted,frame));
  plates[settings.name] = {palette:plate.palette, map:packed(plate.map),
    attributes:packed(plate.attributes), tiles:packed(plate.tiles), patches:plate.patches};
  console.log(settings.name, plate.tiles.length/16, 'patterns;', plate.patches.length, 'patches');
}
const lines = Object.entries(plates).map(([name,p]) => {
  const packedFields = ['map','attributes','tiles'].map(key => {
    const chunks = p[key].match(/.{1,96}/g).map(s => '      '+JSON.stringify(s));
    return '    '+key+':\n'+chunks.join(' +\n')+',';
  });
  const fields = [
    '    palette: [\n'+p.palette.reduce((lines,c,i) => {
      if (i%4 === 0) lines.push('      ');
      lines[lines.length-1] += c+(i%4 === 3 ? ',' : ', ');
      return lines;
    }, []).join('\n')+'\n    ],',
    ...packedFields,
    '    patches: [\n'+p.patches.map(p => '      '+JSON.stringify(p)+',').join('\n')+'\n    ],',
  ].join('\n');
  return '  '+name+': {\n'+fields+'\n  },';
});
writeFileSync(join(proof,'plates.mjs'), '// RGB555 palettes, row-major tile indices and CGB 2bpp patterns.\n'+
  '// Each cel substitutes one tile and retains its base palette.\n'+
  'export const plates = {\n'+lines.join('\n')+'\n};\n');
