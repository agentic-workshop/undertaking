// ONO-085. All widths are native pixels. A row is eight LCD scanlines.
// The reader consumes the same House glyphs as campaign/display.c.
import {execFileSync} from 'node:child_process';
import {mkdtempSync, readFileSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';

const mine = fileURLToPath(new URL('../../../', import.meta.url));
const fail = message => { throw new Error('Codex layout: ' + message); };

// The House exporter adds lowercase and rotates each glyph eight ways.
// Always regenerate privately so clean and incremental builds agree.
function lettering() {
  const temp = mkdtempSync(join(tmpdir(), 'undertaking-face-'));
  try {
    execFileSync(process.execPath, ['house/art/export.mjs', temp], {cwd: mine});
    const face = readFileSync(join(temp, 'face.h'), 'utf8');
    function numbers(name, length) {
      const body = face.split(name + ' = {')[1]?.split('};')[0];
      const data = body?.match(/0x[0-9a-f]+|\d+/gi)?.map(Number);
      if (data?.length !== length) fail('unexpected House table ' + name);
      return data;
    }
    return {advance: numbers('advance[]', 93), glyphs: numbers('face[][8][8]', 93 * 64),
            paper: numbers('house_brass[4]', 4)};
  } finally {
    rmSync(temp, {recursive: true, force: true});
  }
}

const {advance, glyphs, paper} = lettering();
export const palette = Object.freeze({ink: paper[0], etch: paper[1], brass: paper[2], paper: paper[3]});
export const footer = 'A Go  B Back  Sel Home  Start Exit';
const fallback = '?'.charCodeAt(0) - 32;
const supports = advance.map((width, i) => width && (i === fallback ||
  glyphs.slice(i*64, i*64+8).some((value,y) => value !== glyphs[fallback*64+y])));

export function measure(text) {
  if (typeof text !== 'string') fail('expected a string');
  let width = 0;
  for (const c of text) {
    const index = c.charCodeAt(0) - 32;
    if (!supports[index]) fail('unsupported glyph ' + JSON.stringify(c) + ' in ' + JSON.stringify(text));
    width += advance[index];
  }
  if (text.length > 39) fail('over 39 bytes: ' + text);
  return width ? width-1 : 0;
}

// The proof sheet reads the exact unrotated cut of each letter.
export function glyphRows(c) {
  if (!measure(c) || c.length !== 1) fail('expected one printable character');
  const offset = (c.charCodeAt(0) - 32) * 64;
  return glyphs.slice(offset, offset+8);
}

function fit(text, max, role) {
  const width = measure(text);
  if (!text.trim()) fail('empty ' + role);
  if (width > max) fail(role + ' needs ' + width + 'px, limit ' + max + 'px: ' + text);
  return width;
}

// [first, last] are inclusive. A link always keeps the same space at the foot.
function template(start, lines, items = null, inset = 14) {
  return Object.freeze({start, title: start, parent: start+1, inset,
    lines: lines && Object.freeze(lines), items: items && Object.freeze(items),
    links: items ? null : Object.freeze([15,16]), footer: 17});
}
export const templates = Object.freeze({
  article: template(5, [7,14]), text: template(0, [2,14]), portrait: template(10, [12,14]),
  specimen: template(5, [12,14]), index: template(5, null, [8,15]),
  section: template(5, null, [8,15], 25),
});

export function captionSlots(labels, compact = true) {
  if (!Array.isArray(labels) || labels.length < 1 || labels.length > 4) fail('expected 1 to 4 captions');
  const n = labels.length;
  if (typeof compact !== 'boolean' || (compact && n === 4)) fail('invalid compact caption mode');
  const centers = [null, [80], [44,116], [27,80,133], [20,60,100,140]][n];
  const max = [0,130,58,40,36][n];
  return centers.map((mid, i) => {
    const width = fit(labels[i], max, 'caption ' + (i+1));
    const iconX = compact ? Math.floor(mid - (width+10)/2) : null;
    const x = compact ? iconX + 10 : Math.floor(mid - width/2);
    return {x, iconX, mid, row: 11, width, max};
  });
}

// Reserve every possible cursor site, even on rows without the current focus.
// Empty margins inside a stamp stay exclusive to that stamp.
function checkBounds(runs, markers, art) {
  const rectangles = [...art,
    ...runs.map(({role, x, row, width}) => ({role, x, y: row*8, w: width, h: 8})),
    ...markers.map(({x, row}) => ({role: 'pointer', x, y: row*8, w: 8, h: 8}))];
  for (const [i, a] of rectangles.entries()) {
    if (a.x < 0 || a.x+a.w > 160 || a.y < 0 || a.y+a.h > 144)
      fail(a.role + ' exceeds the LCD');
    for (let j = 0; j < i; j++) {
      const b = rectangles[j];
      if (b.x < a.x+a.w && a.x < b.x+b.w && b.y < a.y+a.h && a.y < b.y+b.h)
        fail(a.role + ' overlaps ' + b.role);
    }
  }
}

/** Check a resolved leaf. Text and numbers are literal player-facing values,
 * not identifiers. The compiler resolves destinations, icons and disclosure. */
export function layout({template: name, title, parent, page, pages,
                        lines = [], links = [], items = [], captions = [],
                        compact = true, aside = false, vertical = false}) {
  if (!Object.hasOwn(templates, name)) fail('unknown template ' + name);
  const grid = templates[name];
  if (!Number.isInteger(page) || !Number.isInteger(pages) || page < 1 || page > pages || pages > 99)
    fail('expected 1 <= page <= pages <= 99');
  if (typeof aside !== 'boolean' || (aside && name !== 'section')) fail('aside requires a section');
  const runs = [], markers = [], art = [];
  function image(role, x, y, w, h) { art.push({role, x, y, w, h}); }
  function run(role, text, row, left, max, style) {
    const width = fit(text, max, role);
    const x = left ?? Math.floor((160-width)/2);
    runs.push({role, text, row, x, width, max, ink: style === 2 || style === 3 ? 2 : 3, style});
  }
  if (grid.start) image('plate', 0, 0, 160, grid.start*8);
  run('title', title, grid.title, null, 144, 3);
  fit(parent, 90, 'parent');
  if (parent.length > 27) fail('parent exceeds the 27 byte pager allowance');
  const turn = vertical ? (pages>1 ? '   Up/Dn ' : '   ') : '   L/R ';
  run('parent', parent + turn + page + '/' + pages, grid.parent, 5, 150, 2);

  if (!Array.isArray(captions)) fail('captions must be an array');
  if (name === 'specimen') {
    const slots = captionSlots(captions, compact);
    for (const [i, slot] of slots.entries()) {
      const {x, iconX, mid, row, max} = slot;
      if (compact) {
        image('pose', mid-12, 60, 24, 24);
        image('icon', iconX, row*8, 8, 8);
      } else if (slots.length === 1) image('train', 40, 60, 80, 24);
      else if (slots.length === 2) image('warning', mid-8, 68, 16, 8);
      else if (slots.length === 4) image('gauge', mid-4, 68, 8, 8);
      else fail('three poses require compact marks');
      run('caption', captions[i], row, x, max, 0);
    }
  } else if (captions.length) fail('captions require a specimen');
  if (aside) image('aside', 111, 74, 24, 24);

  for (const [role, values, zone] of [['body',lines,grid.lines], ['item',items,grid.items],
                                      ['link',links,grid.links]]) {
    const count = zone ? zone[1] - zone[0] + 1 : 0;
    if (!Array.isArray(values) || values.length > count) fail(name + ' allows ' + count + ' ' + role + ' rows');
    if (role === 'item' && name === 'section' && !values.length) fail('section has no items');
    for (const [i, text] of values.entries()) {
      const row = zone[0] + i;
      if (role === 'body') {
        if (text !== '') run(role, text, row, 5, 150, 0);
      } else {
        const x = grid.inset;
        markers.push({x: 3, row});
        if (x === 25) image('badge', 13, row*8, 8, 8);
        run(role, text, row, x, aside ? 72 : 155-x, x === 25 ? 5 : 4);
      }
    }
  }
  if (name === 'index' && !items.length) run('body', 'No entries here.', 8, 5, 150, 0);
  run('footer', footer, 17, null, 150, 2);
  checkBounds(runs, markers, art);
  return {start: grid.start, runs, markers, art};
}
