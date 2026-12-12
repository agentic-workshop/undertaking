// ONO-083. Read the displayed labels and their actual target slots. No saved
// positions, related shortcuts, private text or generated ROM manifest needed.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {articles, link} from '../../../mine/campaign/codex/compiler/link.mjs';
import {example, legacy, ranges, shelves} from '../../../mine/campaign/codex/catalogue/shelf.mjs';
import {measure} from '../../../mine/campaign/codex/pages/layout.mjs';

const read = path => readFileSync(new URL('../../../'+path, import.meta.url));
const terms = entry => [entry.title, ...entry.aliases];
const spoken = text => text.toUpperCase().replace(/^1X /,'ONE TIMES ').replace(/^\$48 /,'FORTY EIGHT ');

// Every leg starts on leaf 1, row 1. Right changes leaf and resets focus.
// A route is a sequence of [leaf, row] selections, each followed by A.
function trace(records, entries, sections) {
  function choices(node, role='item') {
    return node.pages.flatMap((page, leaf) => {
      const labels = page.runs.filter(r => r.role === role);
      assert.equal(labels.length, page.targets.length, node.key);
      assert(labels.length <= (role === 'link' ? 2 : 8));
      return labels.map(({text}, i) => ({text, at:[leaf+1,i+1], node:records[page.targets[i]]}));
    });
  }
  const root = records[0], menu = choices(root);
  assert.equal(root.key,'contents');
  const az = menu.filter(x => x.text === 'A to Z');
  assert.deepEqual(az.map(x => x.at),root.pages.map((_,i) => [i+1,1]));
  assert(az.every(x => x.node === records[1] && x.node.key === 'ranges'));
  const homes = menu.filter(x => x.node.kind === 'section');
  assert.deepEqual(homes.map(x => x.text),sections.map(s => s.title));
  const subjects = new Map(), names = new Map();
  for (const [i, section] of homes.entries()) {
    assert.equal(section.node.key,sections[i].key);
    const items = choices(section.node);
    assert.deepEqual(items.map(x => x.node.key),sections[i].entries);
    for (const {text, at, node} of items) {
      assert.equal(node.home,section.node.key);
      assert.equal(text,node.title);
      assert(!subjects.has(node.key));
      subjects.set(node.key,{node,path:[section.at,at]});
    }
  }
  const groups = choices(az[0].node), empty = [];
  assert.deepEqual(groups.map(g => g.text.replaceAll(' ','')),ranges);
  assert.equal(ranges.join(''),'ABCDEFGHIJKLMNOPQRSTUVWXYZ');
  let last = '';
  for (const [i, group] of groups.entries()) {
    assert.equal(group.node.key,'index_'+ranges[i]);
    const rows = choices(group.node);
    if (!rows.length) {
      assert.equal(group.node.pages.length,1);
      assert(group.node.pages[0].runs.some(r => r.text === 'No entries here.'));
      empty.push(ranges[i]);
    }
    for (const {text, at, node} of rows) {
      const word = spoken(text);
      assert(ranges[i].includes(word[0]) && word > last,text);
      last = word;
      names.set(text,{node,path:[az[0].at,group.at,at]});
    }
  }
  assert.equal(subjects.size,entries.length);
  assert.equal(names.size,entries.flatMap(terms).length);
  let leaves = 0, variants = 0, links = 0;
  const topics = {};
  for (const entry of entries) {
    const {node, path} = subjects.get(entry.key);
    assert.equal(node.kind,'article');
    assert.equal(node.visibility,'public');
    assert.equal(node.title,entry.title);
    assert.equal(node.source,entry.source);
    assert.equal(node.pages.length,entry.pages.length);
    const byName = {};
    for (const term of terms(entry)) {
      const row = names.get(term);
      assert.equal(row?.node,node,term); // Same linked object, including any later variant.
      byName[term] = row.path;
    }
    const related = choices(node,'link');
    assert(related.every(x => x.text === x.node.title));
    links += related.length;
    leaves += node.pages.length;
    for (const [i,p] of node.pages.entries()) {
      assert.equal(p.runs.find(r => r.role === 'title').text,node.title);
      assert.deepEqual(p.targets.map(id => records[id].key),entry.pages[i].see);
      assert.equal(!!p.known,entry.pages[i].requires === 'crisis');
      if (p.known) ++variants;
    }
    topics[entry.key] = {title:node.title, source:node.source, home:node.home,
      leaves:node.pages.length, bySubject:path, byName};
  }
  return {topics,names,summary:{subjects:homes.length, articles:subjects.size,
    leaves, variants, links, indexTerms:names.size, aliases:names.size-subjects.size, empty}};
}

const entries = await articles();
const {topics, names, summary} = trace(link(entries),entries,shelves);
function resolves(term,key) {
  assert.equal(names.get(term)?.node.key,key,term);
  return {key,bySubject:topics[key].bySubject,byName:topics[key].byName[term]};
}

// Match the original mine heading pairs both in source and on the preserved
// cartridge. The old campaign help page has since been rewritten in desk.c.
const old = read('acceptance/undertaking-campaign/cartridge/undertaking.gbc');
const previous = createHash('sha256').update(old).digest('hex');
assert.equal(previous,'0e8d91670c61e73651c4a0a1208bf910c46a9a03ec48a88bb8f4fcb754c7504f');
const book = read('mine/src/book.c').toString().split('static const BookPage pages')[1].split('};')[0];
const folios = Array.from(book.matchAll(/\{\s*"([^"]+)",\s*"([^"]+)"\s*\},/g), m => m.slice(1));
assert.equal(folios.length,9);
assert.deepEqual(folios.flat(),Object.keys(legacy).map(k => k.toUpperCase()));
for (const pair of folios) assert(old.includes(pair.join('\0')+'\0'),pair);
for (const [label,key] of Object.entries(legacy)) resolves(label,key);

const guide = {
  'Time':['travel_time','command','college'],
  'Direct command':['controls','return_house','command'],
  'Appointment':['posting','authority','regent','escalation'],
  'Next objective':['first_shift','drum','first_note','wards','election','ascent'],
};
const journal = {
  'Next objective':guide['Next objective'],
  'Controls & time':['controls','travel_time'],
  'Refinery recipes':['recipe_map','batch'],
  'The three paths':['ascent','resolve'],
};
const original = old.toString('latin1');
function checkOld(title, rows, mapping) {
  const strings = original.split(title+'\0')[1].split('\0');
  assert.deepEqual(rows.map(i => strings[i]),Object.keys(mapping));
  for (const [term,keys] of Object.entries(mapping)) {
    const key = names.get(term)?.node.key;
    assert(keys.includes(key),term);
    for (const k of keys) assert(topics[k],k);
  }
}
checkOld('THE FIELD GUIDE',[0,4,10,15],guide);
checkOld('THE JOURNAL',[4,5,6,7],journal);

const brief = read('references/undertaking/codex/README.md').toString()
  .split('| Find by subject |')[1].split('\n\n')[0].split('\n').slice(2).map(r => r.split('|')[1].trim());
assert.equal(brief.length,10);
const subjects = new Set(shelves.map(s => s.title));
for (const title of brief) assert(subjects.has(title),title);
// Check that every term printed in the subject map still lands on that shelf.
const table = readFileSync(new URL('README.md',import.meta.url),'utf8')
  .split('| Contents | Try in A to Z |')[1].trim().split('\n').slice(1);
const shown = new Set();
for (const row of table) {
  const [,subject,terms] = row.split('|').map(x => x.trim());
  shown.add(subject);
  for (const term of terms.split(', ')) assert.equal(names.get(term)?.node.parent,subject,term);
}
assert.deepEqual(shown,subjects);
const examples = Object.fromEntries(Object.entries({
  'First shift':'first_shift', 'No dividend':'dividends','No Glass':'no_glass',
  'Lift stopped':'lift','Cage':'lift','Empty truck':'stalled_loads'
}).map(([term,key]) => [term,resolves(term,key)]));
assert.notDeepEqual(examples['No dividend'].byName,examples['No Glass'].byName);

// Use the shipped editorial example as-is. Then lengthen its title only in
// memory and check both list entries and the link pointing back at it.
const mini = [{...shelves.find(s => s.key === 'freight'),entries:example.map(e => e.key)}];
const fixture = trace(link(example,mini,{}),example,mini);
assert.equal(fixture.topics.stalled_loads.leaves,2);
assert(fixture.summary.empty.length);
assert.deepEqual(example.map(e => e.pages.map(p => p.see)),[[['lift'],['lift']],[['stalled_loads']]]);
const longTitle = 'Where did the loaded cart go?';
const long = [{...example[0],title:longTitle},example[1]];
const wide = trace(link(long,mini,{}),long,mini);
assert.equal(measure(longTitle),128);
assert(wide.topics.stalled_loads.byName[longTitle]);
const guideTerms = new Set([...Object.keys(guide),...Object.keys(journal)]);
const campaign = Object.fromEntries([...guideTerms].map(t => [t,names.get(t).node.key]));
const report = {summary, previous, oldHeadings:folios.flat().length, campaign, brief, examples,
  fixture:{...fixture.summary,longTitle,pixels:measure(longTitle)}};
if (process.argv.includes('--paths')) Object.assign(report,{legacy,guide,journal,topics});
console.log(JSON.stringify(report));
