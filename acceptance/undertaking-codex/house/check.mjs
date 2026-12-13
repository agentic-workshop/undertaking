// Static disclosure and native lettering check, followed by the campaign model.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {mkdtempSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import entries from '../../../mine/campaign/codex/entries/house/index.mjs';
import mine from '../../../mine/campaign/codex/entries/mine/index.mjs';
import reach from '../../../mine/campaign/codex/entries/reach/index.mjs';
import industry from '../../../mine/campaign/codex/entries/industry/index.mjs';
import {homes, portraits} from '../../../mine/campaign/codex/catalogue/shelf.mjs';
import {specimens, icons} from '../../../mine/campaign/codex/specimens/plates.mjs';
import {measure, layout} from '../../../mine/campaign/codex/pages/layout.mjs';

const house = new Map(entries.map(e => [e.key,e]));
const destinations = new Map([...entries,...mine,...industry,...reach].map(e => [e.key,e.title]));
assert.deepEqual(entries.map(e=>e.key), [...homes.keys()].filter(k=>homes.get(k).lane==='house'));
assert(house.get('dividends').aliases.includes('No dividend'));
for (const [id, next] of [['dividends','Dated statements'], ['statements','Dove Relay']])
  assert.equal(destinations.get(house.get(id).pages[0].see[0]),next);

let width=0, count=0;
for (const {key,title,icon,aliases,pages} of entries) {
  assert(icons[icon]);
  for (const text of [title,...aliases]) assert(measure(text)<=130);
  for (const [i,p] of pages.entries()) {
    // A save slot or a pending dispatch cannot select alternate House copy.
    assert(Object.keys(p).every(k=>['art','plate','lines','see'].includes(k)));
    const spec=specimens[p.plate || 'NONE'];
    const template=p.plate ? 'specimen' : p.art==='NONE' ? 'text' :
      portraits.includes(p.art) ? 'portrait' : 'article';
    const {runs}=layout({template,title,parent:homes.get(key).title,page:i+1,pages:pages.length,
      lines:p.lines,links:p.see.map(k=>destinations.get(k)),captions:spec.labels,compact:spec.compact});
    for (const r of runs) if (r.role==='body') width=Math.max(width,r.width);
    ++count;
  }
}
console.log(entries.length,'public articles,',count,'leaves, widest body row',width,'px');

const cwd=fileURLToPath(new URL('../../../mine/',import.meta.url));
const files=execFileSync('make',['-s','-f','Makefile','-f','-','campaign-proof'],{
  cwd,encoding:'utf8',input:'campaign-proof:\n\t@echo $(C_HOST)\n'
}).trim().split(/\s+/);
const temp=mkdtempSync(join(tmpdir(),'house-articles-'));
try {
  const test=join(temp,'example');
  const source=fileURLToPath(new URL('model.c',import.meta.url));
  execFileSync(process.env.HOST_CC || 'cc',['-std=c99','-Wall','-Werror','-pedantic',
    '-DMINE_HOUSE','-DMINE_CAMPAIGN','-Isrc','-Ihouse','-Icampaign',source,...files,'-o',test],{cwd});
  execFileSync(test,[],{stdio:'inherit'});
} finally {
  rmSync(temp,{recursive:true,force:true});
}
