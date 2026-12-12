// Rebuild the host layout proofs in an isolated directory. No font or ROM input.
// The original six studies supplied the subjects and House engraving treatment.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {crc32, deflateSync} from 'node:zlib';
import {footer, glyphRows, layout, measure, palette, templates} from '../../../mine/campaign/codex/pages/layout.mjs';
import {specimens} from '../../../mine/campaign/codex/specimens/plates.mjs';
import {plate, plates} from '../../../mine/campaign/art/vignettes.mjs';
import {rider} from '../../../mine/house/art/rider.mjs';
import {decode} from '../../../mine/campaign/mine/press.mjs';

const hash = data => createHash('sha256').update(data).digest('hex');
const paper = Object.values(palette);
const rgb = value => [0,5,10].map(shift => (value >> shift & 31) * 8);
const study = (key, template, art, title, parent, options) =>
  ({key, template, art, title, parent, page: 1, pages: 1, focus: 0, ...options});
const pages = [
  study('contents','section','paper','FIELD CODEX','Contents',{
    items: ['First shift','Gauges','Mine works','Freight','Threats','Pit accounts','The House','A to Z'],
    icons: ['JOURNAL','STEAM','DRILL','CART','THREATS','TILL','HOUSE','INDEX'],
    focus: 3, aside: true, pages: 2}),
  study('freight','section','rail','FREIGHT','Contents',{
    items: ['Ore route','Stalled loads','Drill','Rail','Cart','Lift','Crane','Truck sales'],
    icons: ['FREIGHT','CART','DRILL','RAIL','CART','CAGE','CRANE','TRUCK'],
    focus: 5, aside: true, pages: 2}),
  study('route','specimen','rail','ORE ROUTE','Freight',{
    plate: 'ROUTE', lines: ['A cart takes ore to the lift.', 'The crane fills the truck.'],
    links: ['Truck sales','Stalled loads']}),
  study('threats','specimen','cave','THREATS','Mine works',{
    plate: 'THREATS', lines: ['The small marks show each','threat as it appears at 1x.'],
    links: ['Reading the gauges','Breach reports']}),
  study('inez','portrait','rider','INEZ SHAW','The House',{
    lines: ['Retain Inez, then choose','a post. An officer can hold','one post at a time.'],
    links: ['Posting an officer','The House desk']}),
  study('travel','specimen','express','RAIL TRAVEL','Travel',{
    plate: 'TRAIN', lines: ['A shows the arrival shift.','Your holdings keep working.','B cancels the trip.'],
    links: ['Dated statements','Saint Orra']}),
  study('index','index','paper','G TO I','A to Z',{
    items: ['Gallery','Gauges','Glass','Hearing','Heat','House cash','Ichor','Inez Shaw'],
    focus: 7, page: 2, pages: 12}),
  study('stalled','article','pit','STALLED LOADS','Freight',{
    lines: ['An empty truck is a symptom.','Is ore reaching the surface?', '',
            'Open the lift and read its','condition before you spend.','',
            'If it needs steam, inspect','the boiler.'],
    links: ['Lift','Boiler'], page: 2, pages: 2}),
  study('post','text',null,'DATED STATEMENTS','The House',{
    page: 12, pages: 12, focus: 1,
    lines: ['Example     Shift 34','Your statement says Report 32.','The next post is due at 36.', '',
            'Six ore sold for $30.','Wages and coal took $4.','The rider carries $26','and two Salt.', '',
            'At 35 the old figures stand.','At 36 the rider brings','Report 33 and the proceeds.','Check the date first.'],
    links: ['Where is my dividend?','Dove Relay']}),
  study('cart','specimen','rail','LOADED CART','Freight',{
    plate: 'CART', lines: ['Look for ore above the rim.','A full cart needs a clear','route to the lift.'],
    links: ['Rail','Lift']}),
  study('gauges','specimen','pit','GAUGES','First shift',{
    plate: 'GAUGES_TOP', lines: ['The first line of the panel','belongs to the pit. The till','is separate from House cash.'],
    links: ['Pit accounts','Threats'], pages: 2}),
  study('warnings','specimen','cave','WARNINGS','Gauges',{
    plate: 'WARNINGS', lines: ['Look for the ! mark.','Check which gauge carries it','before placing an order.'],
    links: ['Pit arrears','Underground threats']}),
];

function plan({plate: key, ...data}) {
  const art = specimens[key];
  return layout(art ? {...data, captions: art.labels, compact: art.compact} : data);
}

const errors = {};
function reject(name, input, pattern) {
  assert.throws(() => plan(input), error => {
    errors[name] = error.message;
    return pattern.test(error.message);
  }, name);
}
const article = pages.find(p => p.key === 'stalled');
const section = pages[0];
const index = pages.find(p => p.key === 'index');
reject('width', {...article, lines: ['W'.repeat(26)]}, /155px, limit 150px/);
reject('bytes', {...article, lines: ['i'.repeat(40)]}, /39 bytes/);
reject('title', {...article, title: 'W'.repeat(25)}, /title needs/);
reject('parent', {...article, parent: 'W'.repeat(16)}, /parent needs/);
reject('unsupported', {...article, lines: ['No ore…']}, /unsupported glyph/);
reject('fallback', {...article, lines: ['[Ore]']}, /unsupported glyph/);
reject('body', {...article, lines: Array(9).fill('W')}, /8 body rows/);
reject('portrait', {...pages[4], lines: Array(4).fill('W')}, /3 body rows/);
reject('list', {...section, items: [...section.items,'Extra']}, /8 item rows/);
reject('longest index label', {...index, items: ['W'.repeat(24)]}, /143px, limit 141px/);
reject('aside', {...section, items: ['W'.repeat(13)]}, /77px, limit 72px/);
reject('link', {...article, links: ['W'.repeat(24)]}, /143px, limit 141px/);
reject('links', {...article, links: ['A','B','C']}, /2 link rows/);
reject('unlabelled', {...article, template: 'specimen', captions: []}, /1 to 4/);
reject('caption', {...article, template: 'specimen', captions: ['W'.repeat(7),'B','C']}, /limit 40px/);
reject('page', {...article, page: 0}, /page <=/);
reject('pager', {...article, pages: 100}, /pages <= 99/);
const empty = plan({...index, items: []});
assert.deepEqual(empty.markers, []);
assert.equal(empty.runs.find(r => r.row === 8).text, 'No entries here.');
const boundary = plan({...article, title: 'W'.repeat(24), parent: 'W'.repeat(15),
                       page: 99, pages: 99, lines: ['W'.repeat(25), 'i'.repeat(39),
                          "The pit's till: $65,535 + $1?","'A' & 'B' (1/2) <=> 50%"]});
assert.equal(measure(footer), 149);
assert.equal(boundary.runs.find(r => r.role === 'parent').text, 'W'.repeat(15) + '   L/R 99/99');
assert.deepEqual(new Set(pages.map(p => p.template)), new Set(Object.keys(templates)));
for (const p of pages) plan(p);
for (const key of Object.keys(specimens)) {
  if (key !== 'NONE') plan({...pages[2], plate: key});
}
if (process.argv[2] === '--lint') {
  console.log('PASS', pages.length, 'examples,', Object.keys(errors).length, 'expected rejections');
  process.exit();
}

const {directory, figures} = await import('../../../mine/campaign/codex/specimens/sources.mjs');
const screen = readFileSync(new URL('../../../mine/house/screen.c', import.meta.url), 'utf8');
function table(key) {
  return screen.split(key + '[] = {')[1].split('};')[0].match(/0x[0-9a-f]+|\d+/gi).map(Number);
}
const cursor = {pixels: decode(table('marks').slice(16)), palette: table('enamel')};

// RGB555 expansion and 1:1 glyph cuts match the House, including its ruled heading.
function render(fixture) {
  const {runs, markers, art, start} = plan(fixture);
  const pixels = Buffer.alloc(160*144*3).fill(Buffer.from(rgb(palette.ink)));
  const dot = (x,y,c) => {
    assert(x>=0 && x<160 && y>=0 && y<144 && Number.isInteger(c) && c>=0 && c<=32767);
    pixels.set(rgb(c), (y*160+x)*3);
  };
  let patterns = 0;
  if (start) {
    const plateArt = start===10 ? rider() : plate(plates.indexOf(fixture.art));
    assert.equal(plateArt.rows, start);
    assert.equal(plateArt.palette.length, 32);
    assert.deepEqual(plateArt.palette.slice(0,4), paper);
    patterns = plateArt.tiles.length/16;
    assert(patterns <= (start===5 ? 128 : 216));
    assert.equal(plateArt.image.length, 160*start*8*3);
    pixels.set(plateArt.image);
  }
  for (const {x, row, text, style, ink} of runs) {
    const y = row*8;
    if (style===3) {
      for (let i=2; i+5<x; i++) {
        const color = paper[i>4 && i<10 ? 2 : 1];
        dot(i, y+3, color);
        dot(159-i, y+3, color);
      }
      for (const tip of [x-4, 159-(x-4)]) {
        for (const [dx,dy] of [[0,2],[-1,3],[1,3],[0,4]]) dot(tip+dx,y+dy,palette.brass);
      }
    }
    if (style===4) {
      for (const [dx,dy] of [[7,2],[6,3],[8,3],[7,4]]) dot(dx,y+dy,palette.etch);
    }
    let pen=x;
    for (const c of text) {
      glyphRows(c).forEach((bits, j) => {
        for (let i=0; i<8; i++) if (bits & (128 >> i)) dot(pen+i, y+j, paper[ink]);
      });
      pen += measure(c)+1;
    }
  }
  const objects = fixture.icons ? directory(fixture.icons, fixture.focus, fixture.aside)
                               : fixture.plate ? figures(fixture.plate) : [];
  const regions = art.filter(a => a.role!=='plate');
  if (markers.length) {
    const {x,row} = markers[fixture.focus];
    objects.push({...cursor, x, y:row*8});
    regions.push({role:'pointer', x, y:row*8, w:8, h:8});
  }
  const lines = Array(144).fill(0);
  const ramps = new Set(), covered = new Set();
  for (const obj of objects) {
    const region = regions.find(r => obj.x>=r.x && obj.x+8<=r.x+r.w && obj.y>=r.y && obj.y+8<=r.y+r.h);
    assert(region, fixture.key + ' unreserved object ' + obj.source);
    assert.equal(obj.palette.length, 4);
    assert.equal(obj.pixels.length, 64);
    assert(obj.pixels.some(Boolean), fixture.key);
    ramps.add(obj.palette.join(','));
    covered.add(region);
    for (let j=obj.y; j<obj.y+8; j++) lines[j]++;
    obj.pixels.forEach((p,i) => {
      assert(p>=0 && p<=3);
      if (p) dot(obj.x+i%8, obj.y+(i>>3), obj.palette[p]);
    });
  }
  assert.equal(covered.size, regions.length, fixture.key);
  assert(pixels.every(b => b%8===0));
  const peak = Math.max(...lines);
  assert(objects.length<=40 && peak<=10 && ramps.size<=8, fixture.key);
  return {pixels, details: {template:fixture.template, start, runs, markers, art, focus:fixture.focus,
                            patterns, objects:objects.length, peak, objectPalettes:ramps.size}};
}

// Lossless RGB PNG. Scale the contact by exact integer replication.
const word = x => Buffer.from([x>>>24, x>>>16, x>>>8, x]);
function chunk(key, data) {
  const block = Buffer.concat([Buffer.from(key), data]);
  return Buffer.concat([word(data.length), block, word(crc32(block))]);
}
function png(src, w, h) {
  assert.equal(src.length, w*h*3);
  const stride = w*3;
  const rows = Buffer.alloc((stride+1)*h);
  for (let y=0; y<h; y++) src.copy(rows, y*(stride+1)+1, y*stride, (y+1)*stride);
  return Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),
    chunk('IHDR',Buffer.concat([word(w),word(h),Buffer.from([8,2,0,0,0])])),
    chunk('IDAT',deflateSync(rows,{level:9})),chunk('IEND',Buffer.alloc(0))]);
}
function contact(frames, scale) {
  const w=(3*166+6)*scale, h=(Math.ceil(frames.length/3)*150+6)*scale;
  const pixels=Buffer.alloc(w*h*3).fill(Buffer.from([40,24,48]));
  frames.forEach(({pixels:src}, i) => {
    const ox=(i%3*166+6)*scale, oy=(Math.floor(i/3)*150+6)*scale;
    for (let y=0; y<144*scale; y++) {
      for (let x=0; x<160*scale; x++) {
        const offset=(Math.floor(y/scale)*160+Math.floor(x/scale))*3;
        src.copy(pixels,((oy+y)*w+ox+x)*3,offset,offset+3);
      }
    }
  });
  return png(pixels,w,h);
}

const checking = !process.argv[2];
const out = checking ? fileURLToPath(new URL('./', import.meta.url)) : resolve(process.argv[2]);
if (!checking) mkdirSync(out, {recursive:true});
function emit(name, data) {
  const path = join(out, name);
  if (checking) assert.equal(hash(readFileSync(path)), hash(data), name);
  else writeFileSync(path,data);
  return hash(data);
}
const frames = pages.map(render);
const proofs = frames.map(({pixels, details}, i) => {
  const file = String(i+1).padStart(2,'0')+'-'+pages[i].key+'.png';
  return {file, sha256:emit(file,png(pixels,160,144)), ...details};
});
const report = {
  source: 'House lettering, campaign engravings and sprite masks. Source studies only.',
  size:[160,144], tiles:[20,18], tileSize:8, palette, footer, templates, errors,
  nativeSheet:emit('native.png',contact(frames,1)), contact2x:emit('contact.png',contact(frames,2)), proofs
};
emit('proof.json', JSON.stringify(report,null,2)+'\n');
console.log('PASS', proofs.length, 'source proofs,', Object.keys(errors).length, 'expected rejections');
