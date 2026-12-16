// Cabinet cards and their engraved surrounds in native CGB tiles.
import {mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {founders} from './portrait-founders.mjs';
import {sitters} from './portrait-sitters.mjs';
import {page} from '../../house/art/ink.mjs';

const width = 160, rows = 5, height = 8 * rows;
const K = 4, dusk = 5, mould = 6, pearl = 7;
const night = 8, wall = 9, slate = 10, lantern = 11;
const foilDark = 24, foil = 25, amber = 26, gilt = 27;

const hall = '181521 292535 484255 777180';
const settings = [
  '1d1625 3e2b35 71505a b88874', // Mine, coal haze and slag
  '191827 293345 4b6679 7ba5ad', // Rail, steel and winter light
  '221726 413048 745572 ac859e', // Ward, slate roofs and violet dusk
];
const hardware = '251a26 785246 ca9969 f5d294';
const paper = '211b2b 4a4052 aa9097 ffe2c2';

// Read the register at build time so a candidate's seal and wardrobe use
// the same vocation as the hiring interview.
const leaders = readFileSync(new URL('./leaders.c',import.meta.url),'utf8');
const register = leaders.split('static const Candidate candidates')[1]?.split('};')[0] ?? '';
const roles = [...register.matchAll(/,\s*HV_(MINE|RAIL|WARD)\s*\}/g)].map(([,key])=>['MINE','RAIL','WARD'].indexOf(key));
if (roles.length!==48) throw Error('Expected all 48 vocations in the House register');
export function vocation(id) {
  return roles[id];
}

function moulding(a) {
  const {box:b, dot:d, line:l} = a;
  b(K,0,0,159,39);
  b(dusk,1,2,158,36);
  b(K,3,3,156,35);
  l(mould,1,37,158,37); l(dusk,1,38,158,38);
  l(mould,2,1,157,1); l(dusk,2,2,157,2);
  for (const x of [2,157]) {
    l(mould,x,7,x,32);
    for (const y of [6,33]) {
      l(mould,x-2,y,x,y-2,x+2,y,x,y+2,x-2,y);
      d(pearl,x,y);
    }
  }
  for (const x of [10, 13, 146, 149]) {
    d(foil,x,1); d(foil,x,37);
  }
}

function setting(a, role, x, y, mirrored = false) {
  const at = (points) => points.map((p,i) => i % 2 ? p + y : x + (mirrored ? -p : p));
  const l = (ink,...points) => a.line(ink,...at(points));
  const f = (ink,...points) => a.plane(ink,...at(points));
  const d = (ink,u,v) => a.dot(ink,...at([u,v]));
  f(night,0,20,4,9,11,5,16,3,31,3,39,12,42,20,38,26,5,26);
  l(wall,0,20,4,9,12,5,17,3,31,3,39,12,42,20);
  l(wall,0,26,8,25,37,25,42,26);
  if (role === 0) {
    f(wall,1,20,8,13,14,12,20,15,25,11,30,8,34,12,41,18,41,23,0,23);
    l(slate,7,16,14,12,21,15); l(slate,23,15,30,8,34,12);
    l(slate,25,24,27,11,30,11,32,25); l(slate,25,15,32,15);
    l(slate,26,22,31,17,27,17,32,23);
    f(night,10,23,13,18,19,18,23,24);
    l(slate,10,23,13,18,19,18,23,24); d(lantern,16,21); d(slate,16,22);
    l(wall,6,24,37,24); d(slate,6,24); d(slate,34,24);
  } else if (role === 1) {
    f(wall,1,26,2,19,9,15,15,14,20,15,28,12,38,14,41,18,42,25);
    l(slate,2,25,8,14,14,16,18,21); l(slate,31,13,36,13,40,21);
    l(slate,4,22,13,20,31,19,41,17); l(slate,4,25,13,23,31,22,41,20);
    for (const [u,v] of [[9,23],[15,22],[21,21],[28,21],[37,19]]) l(slate,u,v,u+1,v+1);
    l(slate,7,19,7,10,12,10); l(slate,27,17,27,7,32,7);
    l(wall,10,10,20,11,30,7,39,9); d(lantern,11,10); d(lantern,31,7);
  } else {
    f(wall,2,25,2,20,8,19,8,15,11,13,15,17,15,22,18,22,18,16,24,10,29,16,29,21,33,21,33,16,37,13,41,17,41,24);
    l(slate,8,20,8,15,11,13,15,17,15,22);
    l(slate,18,21,18,16,24,10,29,16,29,21);
    l(slate,33,21,33,16,37,13,41,17);
    l(slate,24,10,24,6); d(lantern,24,8); d(lantern,24,18);
    d(slate,11,18); d(slate,20,19); d(slate,28,21); d(lantern,37,19);
  }
}

function cartouche(a) {
  const {oval:o, line:l, dot:d} = a;
  o(mould,79,20,34,18); o(K,79,21,32,17); o(dusk,79,21,30,16);
  l(pearl,49,15,51,12,57,8,63,6); l(mould,45,22,47,16,49,15);
  l(mould,97,5,105,8,109,11,114,18);
  for (const [x,y] of [[54,12],[61,8],[100,8],[107,11],[112,16]]) d(pearl,x,y);
}

function seal(a, x, y, role, offset = 24, sprayScale = 1) {
  const foilDark=offset, foil=offset+1, amber=offset+2, gilt=offset+3;
  const horizontal = (p) => {
    const distance = Math.abs(p);
    return x + (distance <= 10 ? p : Math.sign(p)*(10+Math.round((distance-10)*sprayScale)));
  };
  const at = (points) => points.map((p,i) => i % 2 ? y+p : horizontal(p));
  const l = (ink,...points) => a.line(ink,...at(points));
  const f = (ink,...points) => a.plane(ink,...at(points));
  const d = (ink,u,v) => a.dot(ink,...at([u,v]));
  const o = (ink,u,v,w,h) => a.oval(ink,x+u,y+v,w,h);
  // Bound spray around a die-cut shield. The implement in the field marks vocation.
  for (const sign of [-1,1]) {
    const m = (points) => points.map((p,i) => i%2 ? p : p*sign);
    l(foil,...m([0,13,6,12,13,7,15,1,15,-4]));
    for (const [u,v] of [[7,12],[11,10],[14,7],[15,3],[16,-1]]) {
      l(amber,...m([u,v,u+2,v-1,u+3,v-3]));
      d(foil,u*sign,v-2);
    }
    l(foil,...m([4,-11,6,-14,11,-13,12,-10]));
    d(amber,9*sign,-13);
  }
  f(foilDark,-10,-8,-6,-10,6,-10,10,-8,9,4,6,8,0,12,-6,8,-9,4);
  l(amber,-10,-8,-6,-10,6,-10,10,-8,9,4,6,8,0,12,-6,8,-9,4,-10,-8);
  f(foil,-7,-6,-5,-8,5,-8,7,-6,6,3,3,7,0,9,-3,7,-6,3);
  f(foilDark,-6,-5,-4,-7,5,-7,6,-5,5,3,3,6,0,8,-3,6,-5,3);
  if (role === 0) {
    l(amber,-4,-2,0,-5,4,-2); l(gilt,0,-4,0,4); l(foil,-1,5,1,5);
  } else if (role === 1) {
    o(amber,0,0,4,4); o(foilDark,0,0,3,3); l(amber,-2,-2,2,2);
    l(amber,-2,2,2,-2); d(gilt,0,0);
  } else if (role === 2) {
    l(amber,-4,0,0,-4,4,0); l(amber,-3,0,-3,4,3,4,3,0);
    l(gilt,0,0,0,4); d(amber,0,-1);
  } else {
    l(gilt,-4,-4,-4,4); l(gilt,4,-4,4,4); l(amber,-4,0,4,0);
    d(amber,0,-3); d(amber,0,3);
  }
  o(amber,0,-13,2,1); d(gilt,0,-14);
}

// An interview, a promotion and a new deed all refer to the same person.
// The cast is registered by name as well as ID to catch accidental reordering.
const names = [...register.matchAll(/\{"([^"]+)"/g)].map(m => m[1]);
if (founders.length !== 7 || sitters.length !== 41)
  throw Error('The hiring hall needs 48 complete portraits');
const portraits = [...founders,...sitters];
for (const [i,s] of portraits.entries()) {
  if (s.id !== i || names[s.id] !== s.name ||
      s.rows.length !== 40 || s.rows.some(row => !/^[0-3]{32}$/.test(row)) ||
      s.inks.length !== 5 || s.inks.some(row => !/^(?:[a-f0-9]{6} ){3}[a-f0-9]{6}$/.test(row)) ||
      s.map.length !== 20 || s.map.some(p => !Number.isInteger(p) || p<0 || p>6))
    throw Error('Invalid portrait or staff register mismatch at ' + i);
}

function studioCard(id) {
  const role = vocation(id), sitter = portraits[id];
  const a = page(rows,['181020 39283e 66465d a28686',settings[role],...sitter.inks]);
  // Keep the frame, engraving and seal independent of all five portrait ramps.
  a.lock(1,0,0,159,39);
  a.lock(2,8,0,47,39);
  a.lock(0,112,0,151,39);
  moulding(a);
  setting(a,role,8,5);

  // A continuous bust fills four central tiles. Only the pen number changes
  // at a tile boundary. No facial features are placed or rolled separately.
  for (let row=0;row<5;row++) {
    for (let col=0;col<4;col++) {
      const ink = sitter.map[row*4+col];
      const palette = ink<2 ? ink : ink+1; // reserve slot 2 for the place
      const x = col*8, y = row*8;
      a.lock(palette,64+x,y);
      for (let j=y;j<y+8;j++)
        for (let i=x;i<x+8;i++)
          a.dot(4*palette+Number(sitter.rows[j][i]),64+i,j);
    }
  }
  // Brass picture rails stop at the print. No ornament crosses the sitter.
  for (const side of [-1,1]) {
    const edge = side<0 ? 63 : 96;
    const line = (c,...points) => a.line(c,...points.map((u,i)=>i%2 ? u : edge+side*u));
    const point = (c,x,y) => a.dot(c,edge+side*x,y);
    line(1,0,0,0,39); line(1,2,2,2,37);
    line(2,0,5,0,7); line(2,0,32,0,34);
    line(1,4,2,4,8,2,10,2,14,5,17,5,22,2,25,2,29,4,31,4,37);
    line(1,12,4,16,8,16,12,8,20,16,28,16,32,12,36);
    line(1,2,18,4,20,2,22,0,20,2,18);
    for (const y of [7,20,32]) point(3,2,y);
    const x = side<0 ? 56 : 96;
    a.lock(0,x,0,x+7,39);
  }
  // Keep the vocation mark clear of the 24 × 24 clock at the upper right.
  a.lock(0,104,0,111,39);
  seal(a,122,20,role,0,1/3);
  return a.finish();
}

export function cabinetCard(id) {
  if (!Number.isInteger(id) || id < 0 || id > 48) throw new RangeError('Cabinet card identity');
  if (id<48) return studioCard(id);
  // Retain the House seal's unused ramps at their exact RGB555 values.
  const inks = [hall,settings[2],'281828 483858 785880 b090b0','482030 905048 d89068 f8c090',
              '181020 383040 605060 a08090',hardware,paper];
  const a = page(rows,inks);
  moulding(a);
  setting(a,0,9,5); setting(a,2,150,5,true);
  cartouche(a);
  seal(a,79,20,3);
  a.line(foil,46,20,52,20,56,18,62,20); a.line(foil,96,20,102,18,106,20,112,20);
  a.dot(gilt,55,18); a.dot(gilt,103,18);
  // Keep the engraved finish beneath the bust constant across text pages.
  a.line(mould,40,37,118,37); a.line(dusk,40,38,118,38);
  a.lock(1,0,0,7,39); a.lock(1,152,0,159,39);
  return a.finish();
}

function cabinetSurround(role) {
  const a = page(10, ['181020 39283e 66465d a28686',settings[role],...portraits[0].inks]);
  const {box:b, line:l, dot:d, plane:f, oval:o} = a;
  a.lock(1,0,0,159,79);
  b(K,0,0,159,79);
  l(mould,1,1,158,1); l(dusk,1,2,158,2);
  l(mould,1,77,158,77); l(dusk,1,78,158,78);
  for (const side of [-1,1]) {
    const edge = side<0 ? 47 : 112;
    const line = (c,...points) => l(c,...points.map((u,i)=>i%2 ? u : edge+side*u));
    const point = (c,x,y) => d(c,edge+side*x,y);
    line(mould,0,0,0,79); line(dusk,2,2,2,77);
    line(dusk,5,75,5,24,9,15,15,10,24,8,33,10,39,15,43,24,43,75);
    line(mould,6,70,6,23,11,15,17,11,24,10,31,11,37,15,42,23,42,70);
    line(dusk,7,69,12,72,36,72,41,69);
    line(mould,9,74,39,74);
    line(dusk,16,65,24,68,32,65);
    for (const x of [10,38]) {
      line(dusk,x,26,x,64);
      point(mould,x,28); point(mould,x,62);
    }
    line(mould,21,19,24,16,27,19,24,22,21,19);
    point(pearl,24,19);
    point(pearl,0,8); point(pearl,0,71);
  }
  // Keep both dies below the dial's three rows and clear of the bust.
  for (const x of [24,135]) {
    a.lock(0,x-16,32,x+16,55);
    o(foilDark,x,47,15,13);
    f(K,x-13,39,x-9,33,x+9,33,x+13,39,x+14,52,x+8,59,x-8,59,x-14,52);
    seal(a,x,46,x<80 ? 3 : role,0,2/3);
  }
  return a.finish();
}

function table() {
  const values = [], keys = new Map();
  return {
    values,
    enroll(value) {
      const key = value.join(',');
      if (!keys.has(key)) {
        keys.set(key,values.length);
        values.push(value);
      }
      return keys.get(key);
    },
  };
}

function renderSurround(target) {
  const tiles = table(), maps = [];
  let attrs;
  for (let role=0; role<3; ++role) {
    const frame = cabinetSurround(role);
    attrs ??= frame.attributes;
    if (frame.attributes.some((attr,i)=>attr!==attrs[i]))
      throw Error('The three portrait surrounds must share their palette assignments');
    maps.push(frame.map.map(local=>80+tiles.enroll(frame.tiles.slice(local*16,local*16+16))));
  }
  if (tiles.values.length>120) throw Error('Portrait surround overlaps the text patterns');
  const tileRows = tiles.values.map(tile=>`    {${tile.join(',')}},`).join('\n');
  const mapRows = maps.map(ids=>`    {${ids.join(',')}},`).join('\n');
  writeFileSync(join(target,'portraits_surround.inc'), `/* Generated by campaign/hours/portraits.mjs. */
static const uint8_t surround_tiles[][16] = {\n${tileRows}\n};
static const uint8_t surround_maps[][200] = {\n${mapRows}\n};
static const uint8_t surround_attrs[200] = {${attrs.join(',')}};
`);
}

const mirror = Array.from({length:256},(_,byte)=>{
  let out = 0;
  for (let bit=0;bit<8;bit++) out = (out << 1) | ((byte >> bit) & 1);
  return out;
});
function tileVariant(tile) {
  const across = tile.map(v=>mirror[v]);
  const upside = (pattern) => Array.from({length:16},(_,i)=>pattern[14-i+(i&1)*2]);
  const variants = [tile,across,upside(tile),upside(across)];
  const order = variants.map((v,i)=>[Buffer.from(v).toString('hex'),i]);
  order.sort((a,b)=>a[0]<b[0] ? -1 : a[0]>b[0] ? 1 : 0);
  const flip = order[0][1];
  return [variants[flip],flip];
}

function packedTile(tile) {
  const bytes = [];
  for (let half=0;half<16;half+=8) {
    const cursor = bytes.length;
    bytes.push(0);
    for (let bit=0;bit<8;bit++) if (tile[half+bit]) {
      bytes[cursor] |= 1<<bit;
      bytes.push(tile[half+bit]);
    }
  }
  return bytes;
}

// Eight side tiles on each flank share scenery and insignia across the hall.
// The four central tiles change with the person. Match portraits-render.inc.
function renderBank(target, name, cards) {
  const tiles = table(), ramps = table(), strips = [8,4,8].map(table);
  const cardRows = [], rampRows = [], uses = [];
  for (const card of cards) {
    rampRows.push(Array.from({length:8},(_,i)=>ramps.enroll(card.palette.slice(i*4,i*4+4))));
    const cells = card.map.map((local,i)=>{
      const [shape,flip] = tileVariant(card.tiles.slice(local*16,local*16+16));
      const index = tiles.enroll(shape), palette = card.attributes[i];
      if (palette > 7 || index > 1023) throw Error('Portrait tile descriptor overflow');
      uses[index] = (uses[index] ?? 0)+1;
      return (index << 5) | (flip << 3) | palette;
    });
    const runs = [];
    for (let y=0;y<5;y++) {
      let left = y*20;
      [8,4,8].forEach((span,i)=>{
        runs.push(strips[i].enroll(cells.slice(left,left+span)));
        left += span;
      });
    }
    cardRows.push(runs);
  }
  if (ramps.values.length > 256 || strips.some(t=>t.values.length>256)) throw Error('Portrait strip index overflow');
  const data = [
    ['uint16_t','ramps[][4]',ramps.values],
    ['uint8_t','colours[][8]',rampRows],
    ['uint8_t','bands[][15]',cardRows],
    ['uint16_t','lefts[][8]',strips[0].values],
    ['uint16_t','middles[][4]',strips[1].values],
    ['uint16_t','rights[][8]',strips[2].values],
  ];
  const totalBytes = () => data.reduce((n,[type,,values])=>n+values.flat().length*(type==='uint16_t' ? 2 : 1),0);
  let budget = totalBytes()+tiles.values.length*16;
  const options = tiles.values.map((tile,id)=>{
    const compact = packedTile(tile);
    return {id,compact,saved:14-compact.length};
  }).filter(option=>option.saved>0);
  // Preserve direct 16-byte copies for frequently drawn tiles. Spend the
  // bank budget on the patterns that avoid the most decompression per byte.
  options.sort((a,b)=>b.saved/uses[b.id]-a.saved/uses[a.id]);
  const compact = new Map();
  for (const option of options) {
    // A wholly literal bank needs one unused uint16_t and uint8_t in C99.
    // Count those three bytes before deciding whether any compression is needed.
    if (budget + (compact.size ? 0 : 3) <= 14650) break;
    compact.set(option.id,option.compact);
    budget -= option.saved;
  }
  const slots = [], literal = [], offsets = [], stream = [];
  tiles.values.forEach((tile,id)=>{
    if (compact.has(id)) {
      slots[id] = 1024 | offsets.length;
      offsets.push(stream.length);
      stream.push(...compact.get(id));
    } else {
      slots[id] = literal.length;
      literal.push(tile);
    }
  });
  strips.forEach(strip=>strip.values.forEach(row=>row.forEach((cell,i)=>{
    row[i] = (slots[cell>>5] << 5) | (cell&31);
  })));
  // A wholly literal bank still needs legal C99 arrays for the shared reader.
  if (!offsets.length) { offsets.push(0); stream.push(0); }
  data.push(['uint16_t','offsets[]',offsets],['uint8_t','compressed[]',stream],['uint8_t','patterns[][16]',literal]);
  if (totalBytes()>14650) throw Error(name+' exceeds art bank budget');
  const bytes = (rows,n=16) => rows.map((v,i)=>(Array.isArray(v)?`\n    {${v.join(',')}},`:`${i%n?' ':'\n    '}${v},`)).join('');
  const contents = '/* Generated by campaign/hours/portraits.mjs. */\n'+data.map(([type,key,values])=>
    `static const ${type} ${key} = {${bytes(values)}\n};\n`).join('');
  writeFileSync(join(target,name+'.inc'),contents);
  return {
    profiles:cards.length, storedPatterns:tiles.values.length,
    bytes:totalBytes(), compactPatterns:compact.size,
  };
}

export function writePortraitAssets(target) {
  mkdirSync(target,{recursive:true});
  const cards = Array.from({length:49},(_,id)=>cabinetCard(id));
  const banks = [renderBank(target,'portraits_local',cards.slice(0,22)),renderBank(target,'portraits_reach',cards.slice(22))];
  renderSurround(target);
  console.log('House of Hours portrait data', JSON.stringify(banks));
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  if (!process.argv[2]) throw Error('Specify the generated Hours artwork directory');
  writePortraitAssets(process.argv[2]);
}
