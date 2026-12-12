// ONO-091. Check public text and image identities independently of the compiler.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import mountain from '../../../mine/campaign/codex/entries/mountain/index.mjs';
import {banners, homes, portraits, shelves} from '../../../mine/campaign/codex/catalogue/shelf.mjs';
import {icons, specimens} from '../../../mine/campaign/codex/specimens/plates.mjs';

const campaign = fileURLToPath(new URL('../../../mine/campaign/', import.meta.url));
function names(file, table) {
  const c = readFileSync(campaign + file, 'utf8');
  const values = c.match(new RegExp('\\b' + table + '\\[\\]\\s*=\\s*\\{([^}]+)\\}'));
  return Array.from(values[1].matchAll(/"([^"]*)"/g), x => x[1].toLowerCase()).filter(Boolean);
}
const powers = names('type.h', 'powers');
const endings = names('conclusion.c', 'titles');
assert.equal(powers.length, 3);
assert.equal(endings.length, 4);
const gated = ['chapel.2','awakening.2','clock.1','ascent.2','resolve.1','resolve.2'];
const keys = shelves.find(s => s.key === 'summit').entries;
const permitted = new Set([...banners, ...portraits, 'NONE']);

function safe(value) {
  if (typeof value === 'string') {
    for (const name of [...powers.map(n => n.replace(/^the /, '')), ...endings])
      assert(!value.toLowerCase().includes(name), 'private name in Codex');
  } else if (Array.isArray(value) && value.every(s => typeof s === 'string')) {
    safe(value.join(' '));
  } else if (value && typeof value === 'object') {
    for (const v of Object.values(value)) safe(v);
  }
}
function audit(rows, records) {
  safe(rows);
  assert.deepEqual(rows.map(r => r.key), keys);
  const marked = [];
  for (const row of rows) {
    const compiled = records?.find(r => r.key === row.key);
    if (records) {
      assert.equal(compiled.home, 'summit');
      assert.equal(compiled.title, row.title);
      assert.equal(compiled.pages.length, row.pages.length);
      const labels = records.filter(r => r.kind === 'index').flatMap(r => r.pages)
        .flatMap(p => p.runs.filter(x => x.role === 'item')
          .filter((_, i) => p.targets[i] === compiled.id).map(x => x.text));
      assert.deepEqual(labels.sort(), [row.title, ...row.aliases].sort());
    }
    assert(Object.hasOwn(icons, row.icon));
    row.pages.forEach((p, i) => {
      assert(banners.includes(p.art), 'private portrait');
      assert(Object.hasOwn(specimens, p.plate ?? 'NONE'));
      for (const key of p.see) assert(homes.has(key), 'private target');
      if (p.known || p.requires) {
        assert.equal(p.requires, 'crisis');
        assert.match(p.known[0], /^(Known|Spoilers) /);
        if (p.known[0].startsWith('Spoilers ')) assert.equal(p.lines[0], 'Spoiler warning');
        marked.push(row.key + '.' + (i+1));
      }
      if (!compiled) return;
      const page = compiled.pages[i], isBody = r => r.role === 'body';
      assert.equal(page.art, p.art);
      assert.equal(page.plate, p.plate ?? 'NONE');
      assert.deepEqual(page.targets.map(id => records[id].key), p.see);
      for (const [runs, lines] of [[page.runs,p.lines], [page.known,p.known]]) {
        assert.equal(Boolean(runs), Boolean(lines));
        if (runs) assert.deepEqual(runs.filter(isBody).map(r => r.text), lines.filter(Boolean));
      }
      if (page.known)
        assert.deepEqual(page.known.filter(r => !isBody(r)), page.runs.filter(r => !isBody(r)));
    });
  }
  assert.deepEqual(marked, gated);
  if (!records) return;
  safe(records);
  for (const r of records) for (const [i, page] of r.pages.entries()) {
    assert(permitted.has(page.art), 'private portrait');
    assert.equal(Boolean(page.known), gated.includes(r.key + '.' + (i+1)));
    for (const runs of [page.runs, page.known]) {
      if (runs) safe(runs.map(run => run.text));
    }
  }
}

const records = process.argv[2] && JSON.parse(readFileSync(process.argv[2], 'utf8')).records;
if (process.argv[2]) assert(records?.length);
audit(mountain, records);
for (const [mutate, expected] of [
  [r => r.aliases.push(powers[1]), /private name/],
  [r => { r.pages[0].art = 'MOTH'; }, /private portrait/],
  [r => { r.pages[0].see[0] = 'unseen_power'; }, /private target/],
  [r => { r.pages[0].lines[1] = endings[0]; }, /private name/],
]) {
  const bad = structuredClone(mountain);
  mutate(bad[0]);
  assert.throws(() => audit(bad), expected);
}
console.log(JSON.stringify({subjects: keys.length, leaves: mountain.flatMap(r => r.pages).length,
  marked: gated, rejected: 4, linkedRecords: records?.length}));
