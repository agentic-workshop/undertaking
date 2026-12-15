// Each cycle carries its text and rules in the same cartridge bank.
import {mkdirSync, writeFileSync} from 'node:fs';
import {dirname} from 'node:path';
import {measure} from '../codex/pages/layout.mjs';

const cycles = ['bell', 'stag', 'moth', 'petitions'];
const places = ['HOME_PIT', 'RED_PIT', 'DEEP_PIT', 'DEPOT_YARD', 'RELAY', 'CITY', 'CHAPEL', 'PEAK'];
const holdings = [...places.slice(0, 5), 'GLASSWORKS', 'PHYSIC_ROW', 'ENGINE_HALL', 'SEAL_COURT'];
const goods = ['CINDER', 'SALT', 'ICHOR', 'GLASS', 'TONIC', 'COIL', 'SEAL'];
const factions = ['HF_GLASS', 'HF_PHYSIC', 'HF_ENGINE', 'HF_SEAL', 'HF_UNION', 'HF_BANK', 'HF_CLUB', 'HF_CHAPEL'];
const science = [
  'HAULAGE', 'EXTRACTION', 'ARMOUR', 'GUNNERY', 'SURVEY', 'DRAINAGE', 'BOILERS', 'VENTILATION',
  'LOGISTICS', 'METALLURGY', 'CHEMISTRY', 'BINDING', 'ACCOUNTING', 'BANKING', 'BROKERAGE', 'FRANCHISE',
  'RECRUITING', 'MENTORING', 'DISCIPLINE', 'DIPLOMACY', 'WATCH', 'PATRONAGE', 'ARCHIVES', 'WARDING'
].map(name => 'HX_' + name);
const world = {
  owned: ['CASE_OWNED', value => index(holdings, value, 'holding')],
  tech: ['CASE_TECH', value => science[index(science, value, 'patent')]],
  votes: ['CASE_VOTES', value => number(value, 1, 4, 'votes')],
  charter: ['CASE_CHARTER', value => number(value, 1, 1, 'charter')],
  chapel: ['CASE_CHAPEL', value => number(value, 1, 3, 'Chapel offerings')],
  pits: ['CASE_PITS', value => number(value, 1, 3, 'mine titles')],
  route: ['CASE_ROUTE', value => number(value, 1, 1, 'rail service')]
};

function requireThat(condition, message) {
  if (!condition) throw new Error(message);
}

function index(table, value, field) {
  const i = table.indexOf(value);
  requireThat(i >= 0, field + ' has unknown value ' + value);
  return i;
}

function number(value, floor, ceiling, field) {
  requireThat(Number.isInteger(value) && value >= floor && value <= ceiling,
    field + ' must be ' + floor + '..' + ceiling + ', got ' + value);
  return value;
}

function tuple(value, size, field) {
  requireThat(Array.isArray(value) && value.length === size,
    field + ' needs ' + size + ' values');
  return value;
}

function keys(value, allowed) {
  requireThat(value && typeof value === 'object' && !Array.isArray(value), 'expected an object');
  for (const key of Object.keys(value)) requireThat(allowed.includes(key), 'unknown field ' + key);
}

function prose(value, field) {
  requireThat(typeof value === 'string' && value.trim() && /^[ -~]+$/.test(value),
    field + ' must be nonempty printable ASCII');
  return value.trim().replace(/ +/g, ' ');
}

function single(value, field, width) {
  const line = prose(value, field);
  requireThat(measure(line) <= width, field + ' exceeds ' + width + 'px: ' + line);
  return line;
}

function wrap(value, field) {
  const lines = [];
  let row = '';
  for (const word of prose(value, field).split(' ')) {
    requireThat(measure(word) <= 146, field + ' contains a word too wide: ' + word);
    const next = row ? row + ' ' + word : word;
    if (next.length <= 39 && measure(next) <= 146) row = next;
    else {
      lines.push(row);
      row = word;
    }
  }
  lines.push(row);
  requireThat(lines.length <= 3, field + ' exceeds three LCD rows: ' + value);
  return lines;
}

function stepRule(step, id, closing) {
  const allowed = ['at', 'cash', 'good', 'label', 'text', 'world', 'standing', 'link', 'aid', 'archives'];
  if (closing) allowed.push('result', 'effects');
  keys(step, allowed);
  const at = places[index(places, step.at, 'place')];
  const cash = number(step.cash, 1, 255, 'price');
  let good = 'NONE', amount = 0;
  if (step.good !== undefined) {
    const [name, qty] = tuple(step.good, 2, 'good');
    good = goods[index(goods, name, 'good')];
    amount = number(qty, 1, 4, 'quantity');
  }
  let condition = 'CASE_FREE', evidence = 0;
  if (step.world !== undefined) {
    const [kind, value] = tuple(step.world, 2, 'world');
    requireThat(Object.hasOwn(world, kind), 'unknown world evidence ' + kind);
    const [name, parse] = world[kind];
    condition = name;
    evidence = parse(value);
  }
  let faction = 'NONE', standing = 0;
  if (step.standing !== undefined) {
    const [name, minimum] = tuple(step.standing, 2, 'standing');
    faction = factions[index(factions, name, 'standing')];
    standing = number(minimum, 1, 100, 'minimum standing');
  }
  let link = 'NONE', minimum = 0;
  if (step.link !== undefined) {
    const [file, achieved] = tuple(step.link, 2, 'link');
    link = number(file, 0, id - 1, 'prerequisite case');
    minimum = number(achieved, 1, 4, 'prerequisite stage');
  }
  let aid = 'NONE', verdict = 0, discount = 0;
  if (step.aid !== undefined) {
    const [file, choice, sum] = tuple(step.aid, 3, 'aid');
    aid = number(file, 0, id - 1, 'aid case');
    verdict = 4 + number(choice, 0, 1, 'aid verdict');
    discount = number(sum, 1, Math.min(15, cash - 1), 'aid discount');
  }
  let changes = [];
  if (closing) {
    requireThat(Array.isArray(step.effects) && step.effects.length >= 1 && step.effects.length <= 2,
      'verdict needs one or two faction effects');
    changes = step.effects.map(effect => {
      const [name, delta] = tuple(effect, 2, 'effect');
      requireThat(delta !== 0, 'faction change cannot be zero');
      return [factions[index(factions, name, 'effect faction')], number(delta, -15, 15, 'standing change')];
    });
    if (changes.length === 2)
      requireThat(changes[0][0] !== changes[1][0], 'faction appears twice in one verdict');
  }
  requireThat(step.archives === undefined || step.archives === true, 'archives must be true or omitted');
  const rule = [at, cash, good, amount, condition, evidence, faction, standing, link, minimum,
    aid, verdict, discount, step.archives ? 1 : 0];
  while (changes.length < 2) changes.push(['NONE', 0]);
  const patrons = changes.map(([name]) => name);
  const shift = changes.map(([, delta]) => delta);
  return {
    label: single(step.label, 'label', 137),
    text: wrap(step.text, 'text'),
    result: closing ? wrap(step.result, 'result') : [],
    rule, patrons, shift
  };
}

function validate(cases, cycle) {
  const offset = index(cycles, cycle, 'cycle') * 6;
  tuple(cases, 6, 'cases');
  const files = cases.map((entry, i) => {
    const id = offset + i;
    try {
      keys(entry, ['id', 'title', 'rumor', 'rival', 'relic', 'stages', 'verdicts']);
      number(entry.id, id, id, 'case ID');
      const stages = tuple(entry.stages, 3, 'stages');
      const verdicts = tuple(entry.verdicts, 2, 'verdicts');
      const steps = [...stages, ...verdicts].map((step, j) => stepRule(step, id, j >= 3));
      requireThat(stages.some(step => step.good), 'a stage must use physical evidence');
      requireThat(verdicts[0].label !== verdicts[1].label && verdicts[0].result !== verdicts[1].result,
        'alternative verdict needs its own label and outcome');
      const effectKey = step => JSON.stringify(step.effects.map(effect => [...effect]).sort());
      requireThat(effectKey(verdicts[0]) !== effectKey(verdicts[1]), 'alternative verdict needs different effects');
      if (!i) requireThat(!stages[0].link, 'cycle opening needs independent access');
      return {
        title: single(entry.title, 'title', 138),
        rumor: wrap(entry.rumor, 'rumor'),
        rival: single(entry.rival, 'rival', 146),
        relic: single(entry.relic, 'relic', 138),
        steps
      };
    } catch (error) {
      throw new Error(cycle + ' case ' + id + ': ' + error.message);
    }
  });
  const terms = cases.flatMap(entry => [...entry.stages, ...entry.verdicts]);
  requireThat(terms.some(step => step.link), cycle + ' needs a case prerequisite');
  requireThat(terms.some(step => step.aid), cycle + ' needs a verdict discount');
  return files;
}

function strings(rows) {
  return '{' + Array.from({length: 3}, (_, i) => rows[i] ? JSON.stringify(rows[i]) : '0').join(',') + '}';
}

function source(cycle, files) {
  const rows = files.map(file => {
    const heading = [JSON.stringify(file.title), JSON.stringify(file.rival), JSON.stringify(file.relic), strings(file.rumor)];
    const steps = file.steps.map(({rule, patrons, shift, label, text, result}) =>
      '        {{' + rule.join(',') + ',{' + patrons.join(',') + '},{' + shift.join(',') + '}},' +
      JSON.stringify(label) + ',' + strings(text) + ',' + strings(result) + '}');
    return '    {' + heading.join(',') + ',{\n' + steps.join(',\n') + '\n    }}';
  });
  return `/* Generated by docket.mjs. */
#include "cases.h"
#include <string.h>

typedef struct {
    HoursCaseRule rule;
    const char *label, *brief[CASE_COPY_LINES], *result[CASE_COPY_LINES];
} CaseStep;

typedef struct {
    const char *title, *rival, *relic, *rumor[CASE_COPY_LINES];
    CaseStep steps[CASE_STEPS];
} CaseFile;

static const CaseFile files[CASE_PER_CYCLE] = {
${rows.join(',\n')}
};

void hours_docket_${cycle}(uint8_t id,uint8_t field,uint8_t step,uint8_t line,void *out) MINE_BANKED
{
    const CaseFile *file=&files[id];
    const CaseStep *action=&file->steps[step];
    const char *text=0;
    switch (field) {
    case CASE_TITLE: text=file->title; break;
    case CASE_RUMOR: text=file->rumor[line]; break;
    case CASE_RIVAL: text=file->rival; break;
    case CASE_RELIC: text=file->relic; break;
    case CASE_LABEL: text=action->label; break;
    case CASE_BRIEF: text=action->brief[line]; break;
    case CASE_RESULT: text=action->result[line]; break;
    case CASE_RULE: memcpy(out,&action->rule,sizeof action->rule); return;
    }
    if (text) strcpy(out,text);
}
`;
}

async function load(cycle) {
  const cases = (await import('./stories/' + cycle + '.mjs')).default;
  return validate(cases, cycle);
}

const [command, cycle, output] = process.argv.slice(2);
if (command === '--check' && cycle === undefined) {
  const files = (await Promise.all(cycles.map(load))).flat();
  for (const key of ['title', 'relic'])
    requireThat(new Set(files.map(file => file[key])).size === files.length, 'duplicate case ' + key);
  console.log('Validated ' + files.length + ' cases, 72 stages and 48 verdicts.');
} else if (command === '--story' && cycles.includes(cycle)) {
  const files = await load(cycle);
  if (output) {
    mkdirSync(dirname(output), {recursive: true});
    writeFileSync(output, source(cycle, files));
  } else console.log('Validated six ' + cycle + ' cases, 18 stages and 12 verdicts.');
} else {
  throw new Error('usage: node docket.mjs --check OR --story <cycle> [output.c]');
}
