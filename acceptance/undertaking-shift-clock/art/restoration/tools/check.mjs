import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {readFileSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';

const [dir] = process.argv.slice(2);
if (!dir) throw Error('Usage: node check.mjs output-directory');
const url = path => new URL('../../../../../'+path, import.meta.url);
assert.deepEqual(
  readFileSync(join(dir,'plates.mjs')),
  readFileSync(url('mine/campaign/art/restored/plates.mjs')),
  'Generated portrait patterns differ from the cartridge source',
);
const {restored} = await import(url('mine/campaign/art/restored/restored.mjs'));
const {portrait} = await import(url('mine/campaign/art/portraits.mjs'));
const names = ['rider','director','broker','master','face0','face1','face2','face3','face4','face5'];
const old = Object.fromEntries(await Promise.all(names.map(async (name, id) => [
  name,
  id < 4 ? (await import(url(`mine/house/art/${name}.mjs`)))[name] : () => portrait(id-4),
])));
const W = 160, H = 80, TW = 20, TH = 10;
const expectedBrass = '160f21 684050 e9a653 ffe5b2'.split(' ').map(h => {
  const [r,g,b] = [0,2,4].map(k => parseInt(h.slice(k,k+2),16)>>3);
  return r | g<<5 | b<<10;
});
const display = v => v<<3 | v>>2;

function capture(plate, active) {
  const ids = plate.map.slice();
  for (const [mask,x,y,,alt] of plate.patches)
    if (active & mask) ids[y*TW+x]=alt;
  const rgb = Buffer.alloc(W*H*3);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const index = (y>>3)*TW+(x>>3), attr = plate.attributes[index];
    const tile = (attr&8)*32+ids[index], offset = tile*16+(y&7)*2;
    const shift = 7-(x&7);
    const pen = (plate.tiles[offset]>>shift&1) | ((plate.tiles[offset+1]>>shift&1)<<1);
    const c = plate.palette[(attr&7)*4 + pen];
    const dest = (y*W+x)*3;
    rgb[dest] = display(c&31);
    rgb[dest+1] = display(c>>5&31);
    rgb[dest+2] = display(c>>10&31);
  }
  return rgb;
}

function rgb(filename) {
  return execFileSync('magick',[filename,'-depth','8','RGB:-']);
}
function png(filename, image) {
  execFileSync('magick',['-size',`${W}x${H}`,'-depth','8','RGB:-',filename], {input:image});
}
function changes(a,b) {
  let n = 0, left = W, right = 0, top = H, bottom = 0;
  let rms = 0;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const p = (y*W+x)*3;
    if (a[p] === b[p] && a[p+1] === b[p+1] && a[p+2] === b[p+2]) continue;
    n++;
    left=Math.min(left,x); right=Math.max(right,x);
    top=Math.min(top,y); bottom=Math.max(bottom,y);
    for (let c=0;c<3;c++) rms += (a[p+c]-b[p+c])**2;
  }
  return {pixels:n,bounds:n ? [left,top,right,bottom] : null,
    rmse: Math.round(Math.sqrt(rms/a.length)*100)/100};
}

const rows = [], report = [];
for (const name of names) {
  const plate = restored(name);
  const {tiles,rows:height,map,attributes,patches,palette} = plate;
  const count = tiles.length/16;
  assert.equal(height,TH,name);
  assert.equal(palette.length,32,name);
  assert.deepEqual(palette.slice(0,4),expectedBrass,name);
  assert(palette.every(v => Number.isInteger(v) && v >= 0 && v < 32768), name);
  assert(tiles.every(v => Number.isInteger(v) && v >= 0 && v < 256), name);
  assert(count <= 216 && Number.isInteger(count),name);
  assert.equal(map.length, TW*TH,name);
  assert.equal(attributes.length, TW*TH,name);
  assert(map.every(v => Number.isInteger(v) && v >= 0 && v < count), name);
  assert(attributes.every(v => Number.isInteger(v) && v >= 0 && v < 8), name);
  assert(patches.length > 0 && patches.length <= 24,name);
  assert.equal(new Set(patches.map(([,x,y]) => y*TW+x)).size,patches.length,name);
  for (const [group,x,y,base,alt] of patches) {
    assert([1,2,4].includes(group) && base !== alt,name);
    assert((group !== 4 || name === 'master' || name.startsWith('face')),name);
    assert(x >= 0 && x < TW && y >= 0 && y < TH && !(x >= 17 && y < 3),name);
    assert.equal(base,map[y*TW+x],name);
    assert(alt >= 0 && alt < count,name);
  }
  const row = [];
  for (const [suffix,previous] of [['old',old[name]()], [0,plate],[1,plate],[2,plate],[4,plate]]) {
    const actual = capture(previous, Number(suffix)||0);
    const filename = join(dir,`${name}-${suffix}.png`);
    if (suffix === 'old') png(filename,actual);
    else assert.deepEqual(actual,rgb(filename),`${name} mask ${suffix} render parity`);
    row.push(filename);
  }
  const raster = join(dir,`${name}-row.png`);
  execFileSync('magick',[...row,'+append',raster]);
  rows.push(raster);
  const base = capture(plate,0);
  const alternate = capture(plate,7);
  const changesInCels = [1,2,4].reduce((sum,mask) => sum+changes(base,capture(plate,mask)).pixels,0);
  assert.equal(changes(base,alternate).pixels,changesInCels,name+' combined cels');
  report.push({name, patterns:count, patches:patches.length, paletteCoverage:
    Array.from({length:8},(_,i)=> attributes.filter(p=>p===i).length),
    source:changes(rgb(join(dir,`${name}-source.png`)),base), masks:Object.fromEntries([1,2,4].map(mask=>[mask,changes(base,capture(plate,mask))]))});
}
execFileSync('magick',[...rows,'-append',join(dir,'contact-native.png')]);
writeFileSync(join(dir,'validation.json'),JSON.stringify(report,null,2)+'\n');
console.log('Verified '+names.length+' 160 × 80 portraits and 40 decoded frame images.');
