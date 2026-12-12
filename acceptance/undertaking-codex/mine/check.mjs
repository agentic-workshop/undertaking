// ONO-088. Trace every heading in the nine old folios to one real article.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {lanes, homes, legacy, portraits, banners} from '../../../mine/campaign/codex/catalogue/shelf.mjs';
import {layout, measure} from '../../../mine/campaign/codex/pages/layout.mjs';
import {icons, specimens} from '../../../mine/campaign/codex/specimens/plates.mjs';
import articles from '../../../mine/campaign/codex/entries/mine/index.mjs';

const root = new URL('../../../mine/', import.meta.url);
const book = readFileSync(new URL('src/book.c', root), 'utf8').split('static const BookPage pages')[1].split('};')[0];
const headings = Array.from(book.matchAll(/^        \{ "([^"]+)", "([^"]+)" \},$/gm), m => m.slice(1)).flat();
assert.equal(headings.length, 18);
assert.deepEqual(headings, Object.keys(legacy).map(title => title.toUpperCase()));
assert.deepEqual(articles.map(a => a.key), [...homes.keys()].filter(k => homes.get(k).lane === 'mine'));
const all = new Map(), names = new Map();
for (const lane of lanes) {
  const entries = (await import(new URL('campaign/codex/entries/' + lane + '/index.mjs', root))).default;
  for (const entry of entries) {
    all.set(entry.key, entry.title);
    for (const name of [entry.title, ...entry.aliases]) {
      const term = name.toUpperCase();
      assert(!names.has(term), 'Duplicate term ' + name);
      names.set(term, entry.key);
    }
  }
}
for (const [name, key] of Object.entries(legacy)) assert.equal(names.get(name.toUpperCase()), key);
const gauges = articles.filter(a => homes.get(a.key).key === 'gauges');
assert.deepEqual(gauges.map(a => a.icon),
  ['TILL','ORE','CREW','THREATS','STEAM','FUEL','DEPTH','TRUCK','WARNING']);
assert.deepEqual(gauges.map(a => a.pages[0].plate),
  [...Array(4).fill('GAUGES_TOP'), ...Array(4).fill('GAUGES_BASE'), 'WARNINGS']);

let leaves = 0, links = 0, bodyWidth = 0, terms = 0;
for (const entry of articles) {
  const {title, key, icon, aliases, pages} = entry;
  assert(icons[icon]);
  for (const name of [title, ...aliases]) {
    assert(measure(name) <= 130);
    ++terms;
  }
  for (const [i, p] of pages.entries()) {
    assert(!p.known && !p.requires);
    const {labels: captions, compact} = specimens[p.plate || 'NONE'];
    const template = p.plate ? 'specimen' : p.art === 'NONE' ? 'text' :
      portraits.includes(p.art) ? 'portrait' : 'article';
    if (template === 'article' || template === 'specimen') assert(banners.includes(p.art));
    const {runs} = layout({template, title, parent: homes.get(key).title, page: i+1, pages: pages.length,
      lines: p.lines, links: p.see.map(k => all.get(k)), captions, compact});
    for (const run of runs) if (run.role === 'body') bodyWidth = Math.max(bodyWidth, run.width);
    ++leaves;
    links += p.see.length;
  }
}
console.log(JSON.stringify({headings: headings.length, articles: articles.length, terms, leaves, links, bodyWidth}));
