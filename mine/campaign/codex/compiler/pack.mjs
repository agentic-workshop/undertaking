// One direct record lookup, one local offset table, one banked read. Keep
// single-byte IDs independent of the 16-bit page number and of save data.
import {createHash} from 'node:crypto';
import {mkdirSync, readdirSync, readFileSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {articles,link,root} from './link.mjs';
import {icons,specimens} from '../specimens/plates.mjs';
import {portraits,banners,lanes} from '../catalogue/shelf.mjs';
import {footer} from '../pages/layout.mjs';

const sha = data => createHash('sha256').update(data).digest('hex');
const read = name => readFileSync(join(root,name));
const sharedBanks=[5,9,12,13,14,17];
const plates=Object.keys(specimens);
const art=Object.fromEntries(read('campaign/album.h').toString().split('enum Illus {')[1]
    .split('}')[0].trim().split(/,\s*/).map((name,i)=>[name.slice(2),i]));
for (const [,name,value] of read('campaign/codex/engraving/engraving.h').toString()
     .matchAll(/I_([A-Z]+)=(\d+)/g)) art[name]=Number(value);

const chars = s => Array.from(s,c=>c.charCodeAt(0));
export function packPage(p,runs=p.runs) {
  const choices=runs.filter(r=>r.role==='link' || r.role==='item');
  const out=[art[p.art],p.start,plates.indexOf(p.plate),p.aside?3:p.icons.length?1:0,choices.length];
  for (const [i,r] of choices.entries()) out.push(r.row,p.targets[i],icons[p.icons[i]??'NONE']);
  const captions=[];
  for (const run of runs) {
    if (run.role==='footer') continue;
    if (run.role==='caption') {
      // Every caption has a nonzero X. Byte 1 separates runs on row 11.
      if (!run.x) throw new Error('caption origin zero');
      if (captions.length) captions.push(1);
      captions.push(run.x,...chars(run.text));
    } else out.push(run.row|(run.style<<5),...chars(run.text),0);
  }
  if (captions.length>=40) throw new Error('caption row too long');
  if (captions.length) out.push(11|(6<<5),...captions,0);
  out.push(255);
  if (out.some(n=>!Number.isInteger(n)||n<0||n>255)) throw new Error('invalid record byte');
  return out;
}

function code(values,step=24) {
  let s='';
  for(let i=0;i<values.length;i+=step) s+='    '+values.slice(i,i+step).join(',')+',\n';
  return s;
}
function audit(records) {
  return 'static const CodexAuditLeaf codex_audit[]={\n'+
    records.flatMap(r=>r.pages.map((p,leaf)=>
      '    {'+[r.id,leaf,r.pages.length,p.targets.length].join(',')+',{'+(p.targets.join(',')||'0')+'}}'
    )).join(',\n')+'\n};\n';
}
const called = bank => 'codex_bank_'+bank;
function section(k,part) {
  const offsets=[],stream=[];
  for (const item of part) {
    offsets.push(stream.length);
    item.loc={bank:k,offset:stream.length,bytes:item.data.length};
    stream.push(...item.data);
  }
  if (stream.length+2*offsets.length>11500) throw new Error('bank '+k+' over Codex allowance');
  const c=[
    '#include "codex/reader/unpack.h"',
    'static const uint16_t address[]={',code(offsets,12),'};',
    'static const uint8_t stream[]={',code(stream),'};',
    'void '+called(k)+'(uint8_t n) MINE_BANKED { unpack(stream+address[n]); }',''
  ].join('\n');
  return {c,summary:{bank:k,pages:part.length,text_and_metadata:stream.length,
    lookup:2*offsets.length,stream_sha256:sha(Buffer.from(stream)),c_sha256:sha(c)}};
}

export async function edition(flag) {
  const source=await articles();
  if (!flag) return {source,inputs:[],catalogue:undefined};
  const {trialArticles,inputs}=await import('../../trial/codex.mjs');
  const trial=trialArticles(source,read('campaign/trial.h').toString());
  if (flag==='--trial') return {source:trial,inputs,catalogue:undefined};
  if (flag==='--hours') {
    const {hoursArticles,hoursShelves,hoursInputs}=await import('../../hours/codex.mjs');
    return {source:hoursArticles(trial),inputs:[...inputs,...hoursInputs],catalogue:hoursShelves};
  }
  throw new Error('Unknown Codex edition: '+flag);
}

export function emit(records,dest,extraInputs=[],hours=false) {
  mkdirSync(dest,{recursive:true});
  const write=(name,content)=>writeFileSync(join(dest,name),content);
  const pages=[],extra=[],start=[0];
  for (const r of records) {
    for (const p of r.pages) {
      if (p.known) extra.push({index:pages.length,p,data:packPage(p,p.known)});
      pages.push({p,data:packPage(p)});
    }
    start.push(pages.length);
  }
  const leaves=pages.length;
  pages.push(...extra);
  if (pages.length>65535) throw new Error('too many leaves');
  // Balance by actual byte size while keeping each group contiguous. An
  // entry may straddle two banks but an individual page may never do so.
  const banks=hours ? [...sharedBanks,124] : sharedBanks;
  let left=pages.reduce((total,p)=>total+p.data.length+2,0),first=0;
  const summary=[],dispatch=[];
  for (const [i,k] of banks.entries()) {
    let used=0,count=0;
    const aim=left/(banks.length-i);
    while(first+count<pages.length && (i===banks.length-1 || used<aim)) {
      used+=pages[first+count++].data.length+2;
    }
    if (!count || count>255) throw new Error('invalid group size');
    const block=section(k,pages.slice(first,first+count));
    write('codex_bank'+k+'.c',block.c);
    summary.push({first,...block.summary});
    dispatch.push('    '+(i?'else ':'')+(i===banks.length-1?'':'if (n<'+(first+count)+'u) ')+
        called(k)+'((uint8_t)(n-'+first+'u));');
    first+=count;
    left-=used;
  }
  for (const item of pages) item.p[item.index===undefined?'storage':'alternate']=item.loc;
  const selector=extra.length ? [
    '    if (revealed) switch (n) {',
    ...extra.map(({index},i)=>'    case '+index+'u: n='+(leaves+i)+'u; break;'),
    '    }'
  ] : ['    (void)revealed;'];
  const header=[
    '#ifndef CAMPAIGN_CODEX_PAGES_H','#define CAMPAIGN_CODEX_PAGES_H',
    '#include "album.h"',
    'enum { CODEX_RECORDS='+records.length+' };',
    'void read_leaf(uint8_t id,uint8_t leaf,uint8_t revealed) MINE_BANKED;',
    '#endif',''
  ].join('\n');
  write('codex_pages.h',header);
  write('codex_audit.h',audit(records));
  write('codex_pages.c',[
    '#include <string.h>','#include "codex_pages.h"',
    ...banks.map(k=>'void '+called(k)+'(uint8_t n) MINE_BANKED;'),
    'static const uint16_t first[]={',code(start,12),'};',
    'void read_leaf(uint8_t id,uint8_t leaf,uint8_t revealed) MINE_BANKED',
    '{',
    '    uint16_t n=first[id]+leaf;',
    '    U.leaves=(uint8_t)(first[id+1u]-first[id]);',
    '    U.style[17]=2;',
    '    strcpy(U.line[17],'+JSON.stringify(footer)+');',
    ...selector,...dispatch,'}',''
  ].join('\n'));
  const all=records.flatMap(r=>r.pages);
  const used=new Set(all.map(p=>p.art));
  const usedPlates=new Set(all.map(p=>p.plate));
  const usedIcons=new Set(all.flatMap(p=>p.icons));
  const files=[
    'campaign/codex/catalogue/shelf.mjs','campaign/codex/compiler/link.mjs',
    'campaign/codex/compiler/pack.mjs','campaign/codex/pages/layout.mjs',
    'campaign/album.h','campaign/crossing.inc','assets/glyphs.txt',
    'src/art_assets.c','src/zoom_assets.h','campaign/survey.c',
    ...['campaign/codex/specimens','campaign/codex/engraving','campaign/art',
        'campaign/mine','house/art'].flatMap(dir => readdirSync(join(root,dir))
        .filter(f=>/\.(?:mjs|h)$/.test(f)).map(f=>dir+'/'+f)),
    ...lanes.map(k=>'campaign/codex/entries/'+k+'/index.mjs'),
    ...new Set(records.map(r=>r.source).filter(Boolean)),...extraInputs
  ];
  const manifest={
    schema:1,records,leaves,variants:extra.length,
    generated:Object.fromEntries(['codex_audit.h','codex_pages.c','codex_pages.h']
      .map(f=>[f,sha(readFileSync(join(dest,f)))])),
    inputs:Object.fromEntries(files.sort().map(s=>[s,sha(read(s))])),
    banks:summary,
    illustration_ids:art,plates,icons,
    unused:{art:[...banners,...portraits].filter(k=>!used.has(k)),
      plates:plates.filter(k=>!usedPlates.has(k)),
      icons:Object.keys(icons).filter(k=>k!=='NONE' && !usedIcons.has(k))},
  };
  write('codex.json',JSON.stringify(manifest,null,2)+'\n');
  return manifest;
}

if (process.argv[1]===fileURLToPath(import.meta.url)) {
  const flag=process.argv[3];
  const {source,inputs,catalogue}=await edition(flag);
  const hours=flag==='--hours';
  const m=emit(link(source,catalogue,undefined,hours),process.argv[2],inputs,hours);
  console.log('Codex',m.records.length,'records,',m.leaves,'leaves and',m.variants,
      'alternates in',m.banks.reduce((sum,b)=>sum+b.text_and_metadata+b.lookup,0),'bytes');
}
