import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const source = new URL('../../../mine/campaign/hours/', import.meta.url);
const cycles = [
  ['bell', 'The Bell Below'],
  ['stag', 'The Hollow Stag'],
  ['moth', 'The Moth Queen'],
  ['petitions', 'Civic petitions'],
];
const places = {
  HOME_PIT: 'Home pit',
  RED_PIT: 'Red Pit lease',
  DEEP_PIT: 'Deep Pit lease',
  DEPOT_YARD: 'Iron Depot',
  RELAY: 'Dove Relay',
  CITY: 'Saint Orra',
  CHAPEL: 'Ash Chapel',
  PEAK: 'Mount Orra',
};
const factions = {
  HF_GLASS: 'Glassworks',
  HF_PHYSIC: 'Physic Row',
  HF_ENGINE: 'Engine Hall',
  HF_SEAL: 'Seal Court',
  HF_UNION: 'Pit Union',
  HF_BANK: 'Exchange Bank',
  HF_CLUB: 'Cinder Club',
  HF_CHAPEL: 'Ash Chapel',
};
const stepNames = ['1', '2', '3', 'A', 'B'];
const records = await Promise.all(cycles.map(async ([file]) =>
  (await import(new URL('stories/' + file + '.mjs', source))).default));
const cases = records.flat();
const ids = cases.map(file => file.id);
assert.deepEqual(ids, Array.from({length: 24}, (_, id) => id));

// The native graft stores one reward bit per case ID. Pair the authored
// name with the ID's production enum spelling in the rendered map.
const relicHeader = readFileSync(new URL('relics.h', source), 'utf8');
const relicIds = relicHeader.match(/enum HoursRelicId\s*\{([^}]+)\}/)[1].match(/HR_\w+/g);
assert.equal(relicIds.pop(), 'HR_RELIC_COUNT');
assert.equal(relicIds.length, cases.length);

const twoDigits = id => String(id).padStart(2, '0');
const label = (id, index) => twoDigits(id) + '.' + stepNames[index];
const reference = ([id, progress]) => progress === 4 ?
  twoDigits(id) + ' closed (either verdict)' : label(id, progress - 1) + ' earned';
const rows = cases.flatMap(file => [...file.stages, ...file.verdicts].map((step, index) =>
  ({id: file.id, step, index})));
const realLinks = rows.filter(({step}) => step.link);
const aidLinks = rows.filter(({step}) => step.aid);
const gate = {
  owned: value => 'Lease ' + places[value],
  tech: value => value.replace('HX_', '') + ' I or higher',
  votes: value => value + (value === 1 ? ' ward vote' : ' ward votes'),
  charter: () => 'Charter',
  chapel: value => value + ' Chapel offerings',
  pits: value => value + ' mine leases',
  route: () => 'Commissioned rail line or a freight standing order',
};

// Check that the stage graph can be scheduled under either complete
// choice assignment. Production host plays additionally enforce resources.
for (const choice of [0, 1]) {
  const progress = cases.map(() => 0);
  const remaining = rows.filter(({index}) => index < 3 || index === 3 + choice);
  while (remaining.length) {
    const next = remaining.findIndex(({id, index, step}) =>
      progress[id] === Math.min(index, 3) &&
      (!step.link || progress[step.link[0]] >= step.link[1]));
    assert(next >= 0, 'Unsatisfied stage graph at ' +
      remaining.map(({id, index}) => label(id, index)).join(', '));
    const [{id, index}] = remaining.splice(next, 1);
    progress[id] = index + 1;
  }
  assert(progress.every(value => value === 4 + choice));
}

function requirements(step) {
  const parts = [];
  if (step.link) parts.push(reference(step.link));
  if (step.world) parts.push(gate[step.world[0]](step.world[1]));
  if (step.standing) parts.push(factions[step.standing[0]] + ' standing ≥ ' + step.standing[1]);
  return parts.join('; ') || '—';
}

function quote(step) {
  const parts = [];
  if (step.good) parts.push(step.good[1] + ' ' + step.good[0]);
  if (step.aid) parts.push('−$' + step.aid[2] + ' if ' + label(step.aid[0], 3 + step.aid[1]));
  if (step.archives) parts.push('−$1 per Archives rank');
  return '$' + step.cash + (parts.length ? ' · ' + parts.join(' · ') : '');
}

function effects(step) {
  return step.effects?.map(([faction, change]) =>
    factions[faction] + ' ' + (change > 0 ? '+' : '−') + Math.abs(change)).join(', ') || '—';
}

const output = [
  '# House of Hours case graph',
  '',
  '**Story spoilers.** The step labels identify signed choices and the ledger names each heirloom.',
  '',
  'Generated from the four production docket files by [graph.mjs](graph.mjs).',
  '',
  'A dossier needs stages 1, 2 and 3 in order. Then sign A or B. Either verdict closes the file and grants the same reward ID.',
  'A completed stage opens dependent orders immediately. A discount keyed to a verdict starts only after that verdict is signed.',
  '',
  'The ledger gives base case fees and material consumed on signature. Combine eligible discounts with a minimum fee of $1.',
  'Travel takes shifts. Lease, patent, canvass and market fees are separate. Pit and ward family names vary by deed.',
  'This ledger uses case IDs 00–23. An in-game reference to “File 1” means case 00.',
  '',
  '## Dependencies',
  '',
  'Solid arrows mark a required step or closed file. Dashed arrows show a fee discount. Edge labels identify the receiving step.',
  'See each receiving step below for the exact threshold and the qualifying verdict.',
  '',
  '```mermaid',
  'flowchart LR',
];
for (let cycle=0;cycle<records.length;++cycle) {
  output.push('  subgraph cycle' + cycle + '["' + cycles[cycle][1] + '"]');
  for (const file of records[cycle])
    output.push('    c' + file.id + '["' + twoDigits(file.id) + ' ' + file.title + '"]');
  output.push('  end');
}
for (const {id, index, step} of realLinks)
  output.push('  c' + step.link[0] + ' -->|' + label(id, index) + '| c' + id);
for (const {id, index, step} of aidLinks)
  output.push('  c' + step.aid[0] + ' -. ' + label(id, index) + ' .-> c' + id);
output.push('```','',
  'The ledger contains ' + realLinks.length + ' required links and ' + aidLinks.length + ' choice-dependent fees.',
  '',
  '## Case ledger',
  '');
for (let cycle=0;cycle<records.length;++cycle) {
  output.push('### ' + cycles[cycle][1], '');
  for (const file of records[cycle]) {
    output.push('#### ' + twoDigits(file.id) + ' · ' + file.title, '',
      'Antagonist **' + file.rival + '**. Heirloom **' + file.relic + '** (`' + relicIds[file.id] + '`).',
      '',
      '| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |',
      '| --- | --- | --- | --- | --- |');
    for (const {id, step, index} of rows.filter(row => row.id === file.id))
      output.push('| ' + label(id, index) + ' · ' + step.label + ' | ' + places[step.at] +
        ' | ' + quote(step) + ' | ' + requirements(step) + ' | ' + effects(step) + ' |');
    output.push('');
  }
}
console.log(output.join('\n').trimEnd());
