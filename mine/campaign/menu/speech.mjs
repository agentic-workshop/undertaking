import {writeFileSync} from 'node:fs';
import groups from './voices-lines.mjs';

// Five dark pixels of letter height, drawn on warm paper at both lens scales.
// Narrow punctuation and a two-pixel word space leave room for readable text.
const glyphs = {
  A:'010/101/111/101/101', B:'110/101/110/101/110', C:'011/100/100/100/011',
  D:'110/101/101/101/110', E:'111/100/110/100/111', F:'111/100/110/100/100',
  G:'011/100/101/101/011', H:'101/101/111/101/101', I:'111/010/010/010/111',
  J:'001/001/001/101/010', K:'101/101/110/101/101', L:'100/100/100/100/111',
  M:'101/111/111/101/101', N:'110/101/101/101/101', O:'010/101/101/101/010',
  P:'110/101/110/100/100', Q:'010/101/101/110/011', R:'110/101/110/101/101',
  S:'011/100/010/001/110', T:'111/010/010/010/010', U:'101/101/101/101/111',
  V:'101/101/101/101/010', W:'101/101/111/111/101', X:'101/101/010/101/101',
  Y:'101/101/010/010/010', Z:'111/001/010/100/111',
  ' ':'0/0/0/0/0', '!':'1/1/1/0/1', '?':'110/001/010/000/010',
  '.':'0/0/0/0/1', ',':'00/00/00/01/10', "'":'1/1/0/0/0', '-':'00/00/11/00/00'
};

function draw(text) {
  const letters = [...text.toUpperCase()].map(c => {
    if (!glyphs[c]) throw new Error(`Unsupported speech glyph ${JSON.stringify(c)} in ${text}`);
    return glyphs[c].split('/');
  });
  const ink = letters.reduce((width, glyph) => width + glyph[0].length + 1, -1);
  const tiles = Math.ceil((ink + 5) / 8);
  if (tiles < 1 || tiles > 8) throw new Error(`Speech line is ${ink}px wide: ${text}`);
  const width = tiles * 8;
  const rows = Array.from({length:5}, () => Array(width).fill(0));
  let left = Math.floor((width - ink) / 2);
  for (const glyph of letters) {
    for (let y = 0; y < 5; ++y) {
      for (let x = 0; x < glyph[y].length; ++x) {
        if (glyph[y][x] === '1') rows[y][left + x] = 1;
      }
    }
    left += glyph[0].length + 1;
  }
  const masks = [];
  for (let tile = 0; tile < width; tile += 8) {
    for (const row of rows) {
      masks.push(row.slice(tile, tile + 8).reduce((bits, pixel) => (bits << 1) | pixel, 0));
    }
  }
  return masks;
}

function pack(rows) {
  const bytes = [];
  for (let tile = 0; tile < rows[0].length; tile += 8) {
    for (const row of rows) {
      let low = 0, high = 0;
      for (let x = tile; x < tile + 8; ++x) {
        low = (low << 1) | (row[x] & 1);
        high = (high << 1) | (row[x] >> 1);
      }
      bytes.push(low, high);
    }
  }
  return bytes;
}

const tail = pack(['01333100','00131000','00131000','00010000',
                   '00010000','00000000','00000000','00000000']
  .map(row => [...row].map(Number)));
const lines = Object.values(groups).flatMap(group => group.short);
if (lines.length > 255) throw new Error('Speech IDs must fit a byte');
const tiles = [];
const offsets = [0];
for (const line of lines) {
  tiles.push(...draw(line));
  offsets.push(tiles.length / 5);
}
const hex = n => `0x${n.toString(16).padStart(2, '0')}`;
const rows = Array.from({length:tiles.length / 5}, (_,i) =>
  `    ${tiles.slice(i * 5, (i + 1) * 5).map(hex).join(', ')},`);
writeFileSync(process.argv[2], [
  '/* Generated from voices-lines.mjs by speech.mjs. */',
  `static const uint8_t speech_tail[16] = {${tail.map(hex).join(', ')}};`,
  'static const uint16_t speech_offsets[] = {',
  ...Array.from({length:Math.ceil(offsets.length / 12)}, (_,i) =>
    `    ${offsets.slice(i * 12, (i + 1) * 12).join(', ')},`),
  '};',
  'static const uint8_t speech_tiles[] = {', ...rows, '};', ''
].join('\n'));
