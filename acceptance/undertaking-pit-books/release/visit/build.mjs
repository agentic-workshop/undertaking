// Package Pit Books journals with the stock offline cartridge and visit picker.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {parseArgs} from 'node:util';

const root = fileURLToPath(new URL('../../../../', import.meta.url));
const {values: {build, native, output}} = parseArgs({options: {
  build: {type: 'string', default: join(root, 'mine/build/campaign')},
  native: {type: 'string'}, output: {type: 'string'},
}});
assert(native && output, 'Specify --native DIR and --output FILE');

const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const readJSON = file => JSON.parse(readFileSync(file, 'utf8'));
const scenes = readJSON(new URL('scenes.json', import.meta.url));
const report = readJSON(join(native, 'native.json'));
const primary = readFileSync(join(build, 'Undertaking.html'), 'utf8');
const rom = readFileSync(join(build, 'undertaking.gbc'));
const romHash = hash(rom);
assert.equal(romHash, report.rom_sha256);
assert(primary.includes('<meta name="rom-sha256" content="' + romHash + '">'));
assert(primary.includes("const rom=decode('" + rom.toString('base64') + "')"));

const face = readFileSync(join(build, 'face.h'), 'utf8');
const width = face.match(/advance\[\] = \{([^}]+)\}/)[1].match(/\d+/g).map(Number);
const glyph = [...face.split('face[][8][8]')[1].matchAll(/\{\{([\d,]+)\}/g)]
  .map(match => match[1].split(',').map(Number));
assert(width.length === 93 && glyph.length === 93 && glyph.every(rows => rows.length === 8));

const entries = scenes.map(({save, save_sha256, ...scene}) => {
  const {slug, turn, title, lines, task, cash} = scene;
  const run = report.visits[slug];
  const preview = run.captures.restored;
  const art = run.captures[scene.art];
  const png = readFileSync(join(native, slug, scene.art + '.png'));
  const sav = readFileSync(join(root, save));
  assert.equal(preview.turn, turn);
  assert.equal(preview.cash, cash);
  assert.equal(preview.seed, '51A7');
  assert.equal(sav.length, 8192);
  assert.equal(hash(sav), save_sha256);
  assert.equal(hash(sav), run.source_sha256);
  assert.equal(hash(png), art.sha256);
  assert.equal(png.readUInt32BE(16), 160);
  assert.equal(png.readUInt32BE(20), 144);
  const depths = [57, 35];
  assert.equal(scene.crop.length, depths.length);
  for (const [index, [top, height]] of scene.crop.entries()) {
    assert(top >= 0 && height > 0 && top + height <= 144 && height <= depths[index]);
  }
  for (const line of [title, task, scene.actionLabel, ...lines]) {
    const pixels = [...line].reduce((x, letter) => x + width[letter.charCodeAt(0) - 32], -1);
    assert(pixels <= 148, slug + ' does not fit at ' + pixels + 'px: ' + line);
  }
  return {...scene, seed: preview.seed, preview: ['a', 'a'],
    image: png.toString('base64'), data: sav.toString('base64')};
});

function splice(html, where, replacement) {
  const parts = html.split(where);
  assert.equal(parts.length, 2, 'Expected one insertion point for ' + where);
  return parts.join(replacement);
}

const picker = readFileSync(join(root, 'mine/campaign/player/visiting.js'), 'utf8');
const artEnd = '    rule(14);rule(bottom);';
const artStart = picker.indexOf('    const top={lamps:12,junction:23,rents:26,pit:21};');
const artBlock = picker.slice(artStart, picker.indexOf(artEnd));
assert(artStart >= 0 && artBlock.includes('screen.drawImage'));
let specimen = splice(picker, artBlock, `    const bottom=steps?50:72,depth=bottom-15;
    const [top,height]=item.crop[Number(steps)];
    const inset=(depth-height)>>1;
    fill(0,15,160,depth,'#24132b');
    screen.drawImage(art[shiftIndex],0,top,160,height,0,15+inset,160,height);
`);
specimen = splice(specimen, '    visitLabel();', `
    $('visit-route').replaceChildren(...item.steps.map(text=>{
      const step=document.createElement('li');
      step.textContent=text;
      return step;
    }));
    $('visit-result').textContent=item.result;
    $('visit-spoilers').open=false;
    visitLabel();`);
specimen = splice(specimen, '  const oldLabel=canvas.getAttribute(\'aria-label\');',
  `  const oldLabel=canvas.getAttribute('aria-label');
  const directions=document.createElement('ol');
  directions.id='visit-route';
  act.after(directions,$('visit-spoilers'));`);
specimen = splice(specimen, "    route.textContent='From the title · '+routeWords(item.preview).join(' → ')+'.';",
  "    route.textContent='From the title, choose Enter and then Resume.';");
specimen = splice(specimen, "    act.textContent=item.goal+' '+routeWords(item.action).join(' → ')+'.';",
  "    act.textContent=item.goal;");
specimen = splice(specimen, "      label(6,105,routeWords(item.action).join('  '),paper);",
  "      label(6,105,item.actionLabel,paper);");
specimen = splice(specimen, 'Progress stays in this tab. Save in the game, then export a copy before reloading or closing. Your regular House stays separate.',
  'This visit stays in this tab. Save in the game, then export a copy before reloading or closing.');

const payload = JSON.stringify({entries, glyph, width}).replaceAll('<', '\\u003c');
const primaryHash = hash(primary);
let html = splice(primary, '<title>Undertaking · Saint Orra</title>',
  '<title>Undertaking · Pit Books saved shifts</title><meta name="player-sha256" content="' + primaryHash + '">');
html = splice(html, '</svg>Saint Orra</h1>', '</svg>Pit Books</h1>');
html = splice(html, '  <h3>Cartridge journal</h3>', `  <details id="visit-spoilers">
    <summary>Expected result · spoilers</summary>
    <p id="visit-result"></p>
  </details>
  <h3>Cartridge journal</h3>`);
html = splice(html, 'const $=id=>document.getElementById(id);',
  '(function(localStorage){\nconst $=id=>document.getElementById(id);\n' +
  'const visitor=' + payload + ';\n' + specimen);
html = splice(html, "storageKey='undertaking.journal.'", "storageKey='undertaking.visit.'");
html = splice(html, 'function journalLabel(){', 'function journalLabel(){\n  if(visitLabel())return;');
html = splice(html, '  boot(archive);', '  await pickShift(screen);\n  boot(archive);');
html = splice(html, 'start().catch(failure);', `start().catch(failure);
})(new class {
  #copies=new Map();
  getItem(key){return this.#copies.get(key)??null}
  setItem(key,value){this.#copies.set(key,value)}
}());`);
assert.equal((html.match(/const rom=decode\('/g) || []).length, 1);
writeFileSync(output, html);
console.log('Packed', entries.length, 'visits', hash(html));
