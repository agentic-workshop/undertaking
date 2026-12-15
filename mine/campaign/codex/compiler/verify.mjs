// A stand-alone test of the linker and the byte stream read by unpack.h.
// Two private output trees prevent stale pages from satisfying the test.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdtempSync, readFileSync, readdirSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {example} from '../catalogue/shelf.mjs';
import {specimens} from '../specimens/plates.mjs';
import {measure, footer} from '../pages/layout.mjs';
import {link, root} from './link.mjs';
import {edition, emit, packPage} from './pack.mjs';

const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const read = (...path) => readFileSync(join(...path));
const home = [{lane:'mine',key:'freight',title:'Freight',art:'RAIL',
               icon:'TRUCK',entries:example.map(e => e.key)}];
const rejected = [];
function rejects(name,expected,check) {
  assert.throws(check,expected,name);
  rejected.push(name);
}
function bad(name,expected,change) {
  const [a,b]=structuredClone(example), sections=structuredClone(home);
  const rows=[a,b], former={};
  change(a,a.pages[0],rows,sections[0],former);
  rejects(name,expected,()=>link(rows,sections,former));
}
bad('duplicate key',/duplicate article/, (a,p,rows)=>rows.push(a));
bad('duplicate home',/duplicate home/, (a,p,r,h)=>h.entries.push(a.key));
bad('duplicate menu',/duplicate record/, (a,p,r,h)=>h.key='ranges');
bad('missing key',/missing article/, a=>delete a.key);
bad('private key',/private/, (a,p,r,h)=>h.key='the_empty_chair');
bad('invalid identifier',/invalid key/, (a,p,r,h)=>a.key=h.entries[0]='bad key');
bad('unfiled article',/orphan/, (a,p,r,h)=>h.entries.shift());
bad('unknown rule',/unknown rule/, a=>a.source='src/unwritten.c');
bad('missing aliases',/no aliases/, a=>a.aliases=[]);
bad('duplicate alias',/duplicate index term/, a=>a.aliases.push('lIfT'));
bad('lost heading',/missing former heading/, (a,p,r,h,v)=>v['Old title']='lift');
bad('missing link',/unresolved link/, (a,p)=>p.see.push('absent'));
bad('list as a link',/unresolved link/, (a,p)=>p.see=['contents']);
bad('duplicate edge',/invalid related/, (a,p)=>p.see.push(p.see[0]));
bad('unsupported glyph',/unsupported glyph/, (a,p)=>p.lines[0]='A snowflake ❄');
bad('text bytes',/over 39 bytes/, (a,p)=>p.lines[0]='i'.repeat(40));
bad('title width',/invalid label/, a=>a.title='W'.repeat(31));
bad('ink overflow',/body needs/, (a,p)=>p.lines[0]='W'.repeat(31));
bad('too many rows',/allows 3 body/, (a,p)=>p.lines.push('More'));
bad('empty text',/missing body/, (a,p)=>p.lines=['']);
bad('no pages',/invalid leaf count/, a=>a.pages=[]);
bad('three-digit pager',/invalid leaf count/, (a,p)=>a.pages=Array(100).fill(p));
bad('unknown icon',/invalid icon/, a=>a.icon='NONE');
bad('unknown plate',/invalid plate/, (a,p)=>p.plate='GHOST');
bad('invalid illustration',/invalid art/, (a,p)=>p.art='GHOST');
bad('sprite on portrait',/invalid plate/, (a,p)=>p.art='RIDER');
const original = specimens.ROUTE.labels;
try {
  specimens.ROUTE.labels=[];
  bad('unlabelled specimens',/missing specimen caption/, ()=>{});
  specimens.ROUTE.labels=['A caption that cannot fit','Lift','Crane'];
  bad('clipped caption',/caption 1 needs/, ()=>{});
} finally { specimens.ROUTE.labels=original; }
bad('private heading',/private entry/, a=>a.visibility='crisis');
bad('private alias',/private or invalid/, a=>a.aliases.push('The Moth Queen'));
bad('private lines',/private or invalid/, (a,p)=>p.lines=['The Hollow','Stag']);
bad('private target',/unresolved link/, (a,p)=>p.see=['the_warden']);
bad('misspelt gate',/unexpected page field/, (a,p)=>p.require='crisis');
bad('missing alternative',/invalid visibility/, (a,p)=>p.requires='crisis');
bad('unmarked alternative',/invalid visibility/, (a,p)=>p.known=['Something changes']);
bad('outside the summit',/invalid visibility/, (a,p)=>{
  p.requires='crisis'; p.known=['Known   Notice'];
});
bad('unguarded disclosure',/missing disclosure label/, (a,p,r,h)=>{
  h.key='summit'; p.requires='crisis'; p.known=['Spoilers   Notice'];
});
const fixture = structuredClone(example);
while(fixture[0].pages.length<99) fixture[0].pages.push(fixture[0].pages[1]);
fixture[0].pages[98]={art:'NONE',lines:['i'.repeat(39),'W'.repeat(25)],see:['lift']};
const longBook=link(fixture,home,{});
const [stall,lift] = longBook.slice(-2);
assert.equal(stall.aliases.length,2);
assert.deepEqual(stall.pages[98].targets,[lift.id]);
assert.deepEqual(lift.pages[0].targets,[stall.id]);
assert.equal(stall.pages[98].runs.find(r=>r.role==='parent').text,'Freight   L/R 99/99');
rejects('missing art index',/invalid record byte/,()=>packPage({...lift.pages[0],art:'UNKNOWN'}));
const caption = lift.pages[0].runs.find(r=>r.role==='caption');
rejects('oversize caption row',/caption row too long/,()=>packPage(lift.pages[0],
  Array(4).fill({...caption,text:'123456789'})));
rejects('zero caption origin',/caption origin zero/,()=>packPage(lift.pages[0],[{...caption,x:0}]));

// Decode emitted bytes without any packer helpers. Check the choices before
// the rows, all style bits, every terminator and the exact caption origins.
function decode(m,p,runs,raw) {
  let index=0;
  function byte(){assert(index<raw.length,'short record'); return raw[index++];}
  assert.equal(byte(),m.illustration_ids[p.art]);
  assert.equal(byte(),p.start);
  assert.equal(m.plates[byte()],p.plate);
  assert.equal(byte(),p.aside?3:p.icons.length?1:0);
  const choices=runs.filter(r=>['link','item'].includes(r.role));
  const count=byte();
  assert(count<=8);
  assert.equal(count,p.targets.length);
  assert.equal(count,choices.length);
  for(let n=0;n<count;n++) {
    assert.equal(byte(),choices[n].row);
    assert.equal(byte(),p.targets[n]);
    assert.equal(byte(),m.icons[p.icons[n]??'NONE']);
  }
  const rows=new Map();
  for(let tag=byte();tag!==255;tag=byte()){
    const row=tag&31, style=tag>>5;
    assert(!rows.has(row) && row<17);
    const values=[];
    for(let c=byte();c;c=byte()) values.push(c);
    assert(values.length<=39);
    rows.set(row,{style,values});
  }
  assert.equal(index,raw.length);
  const captions=[];
  for(const r of runs) {
    assert.equal(r.width,measure(r.text));
    assert(r.width<=r.max && r.x>=0 && r.x+r.width<=160);
    if (r.role==='footer') {
      assert.equal(r.text,footer); assert.equal(r.row,17);
    } else if (r.role==='caption') {
      if (captions.length) captions.push(1);
      captions.push(r.x,...Buffer.from(r.text));
    } else {
      assert.deepEqual(rows.get(r.row),{style:r.style,values:[...Buffer.from(r.text)]});
      rows.delete(r.row);
    }
  }
  if (captions.length) {
    assert.deepEqual(rows.get(11),{style:6,values:captions});
    rows.delete(11);
  }
  assert.equal(rows.size,0);
}

function check(dest,book,rom) {
  const entries=book.records.flatMap(r=>r.pages);
  const pages=entries.map(p=>[p,p.runs,p.storage])
    .concat(entries.filter(p=>p.known).map(p=>[p,p.known,p.alternate]));
  assert.equal(pages.length,book.leaves+book.variants);
  const banks=[];
  let first=0;
  for (const bank of book.banks) {
    const source=read(dest,'codex_bank'+bank.bank+'.c');
    assert.equal(sha(source),bank.c_sha256);
    const array=name=>source.toString().split(name+'[]={')[1].split('};')[0].match(/\d+/g).map(Number);
    const offsets=array('address'), data=Buffer.from(array('stream'));
    assert.equal(bank.first,first);
    assert.equal(offsets[0],0);
    assert.equal(offsets.length,bank.pages);
    assert.equal(2*offsets.length,bank.lookup);
    assert.equal(bank.text_and_metadata,data.length);
    assert.equal(bank.stream_sha256,sha(data));
    assert(data.length+bank.lookup<=11500);
    const info={bank:bank.bank,pages:bank.pages,bytes:data.length+bank.lookup};
    if (rom) {
      const slice=rom.subarray(bank.bank*16384,(bank.bank+1)*16384);
      const table=Buffer.alloc(offsets.length*2);
      offsets.forEach((offset,n)=>table.writeUInt16LE(offset,n*2));
      for (const [name,pattern] of [['stream',data],['table',table]]) {
        info[name]=slice.indexOf(pattern);
        assert(info[name]>=0 && info[name]===slice.lastIndexOf(pattern),'unlinked '+name);
      }
    }
    for(const [n,offset] of offsets.entries()) {
      const [page,runs,loc]=pages[first++];
      const raw=data.subarray(offset,offsets[n+1]??data.length);
      assert.deepEqual(loc,{bank:bank.bank,offset,bytes:raw.length});
      decode(book,page,runs,raw);
    }
    banks.push(info);
  }
  assert.equal(first,pages.length);
  for (const [path,hash] of Object.entries(book.inputs)) assert.equal(sha(read(root,path)),hash,path);
  for (const [path,hash] of Object.entries(book.generated)) assert.equal(sha(read(dest,path)),hash,path);
  return banks;
}

function checkHours(book) {
  const entries=new Map(book.records.map(record=>[record.key,record]));
  const body=key=>entries.get(key).pages.map(page=>
    page.runs.filter(run=>run.role==='body').map(run=>run.text).join(' ')).join('\n');
  for (const entry of book.records.filter(record=>record.kind==='article')) {
    assert.doesNotMatch(body(entry.key),
      /east (?:gallery|permit|warrant)|mine office|trading takes no time|each private study/i,
      entry.key+' uses an obsolete rule');
  }
  assert.match(body('drum'),/fitter at the lift still needs \$12/);
  assert.match(body('recovery'),/owner|commission one job yourself/i);
  assert.match(body('crew'),/idle hands still draw wages/i);
  assert.match(body('bunker'),/Buy a lot using House cash/);
  assert.match(body('exchange'),/each signed lot takes one quarter/i);
  assert.match(body('college'),/Binding I opens Seals and needs Metallurgy I/);
  assert.match(body('hazards'),/Darkness and Wilds,[^\n]*Politics and Crime/);
  assert.match(body('casework'),/verdict closes a file/i);
  for (const record of book.records) {
    const plural=record.pages.length>1;
    for (const [index,page] of record.pages.entries()) {
      const parent=page.runs.find(run=>run.role==='parent').text;
      assert.equal(parent,record.parent+(plural ? '   Up/Dn ' : '   ')+
        (index+1)+'/'+record.pages.length);
    }
  }
  return ['drum','recovery','crew','bunker','exchange','college','hazards','casework'];
}

const work=mkdtempSync(join(tmpdir(),'undertaking-codex-'));
try {
  const args=process.argv.slice(2);
  const flag=args.at(-1)?.startsWith('--') ? args.pop() : undefined;
  const [current,romPath]=args;
  const a=join(work,'a'), b=join(work,'b'), vertical=flag==='--hours';
  const {source,inputs,catalogue}=await edition(flag);
  const m=emit(link(source,catalogue,undefined,vertical),a,inputs,vertical);
  emit(link([...source].reverse(),catalogue,undefined,vertical),b,inputs,vertical);
  const files=readdirSync(a).sort();
  assert.deepEqual(files,readdirSync(b).sort());
  for (const file of files) {
    assert(read(a,file).equals(read(b,file)),file);
    if(current) assert(read(a,file).equals(read(current,file)),'stale '+file);
  }
  const oversized=structuredClone(m.records);
  for (const r of oversized) r.pages=Array(4).fill(r.pages).flat();
  rejects('bank allowance',/over Codex allowance|invalid group size/,
    ()=>emit(oversized,join(work,'bad'),[],vertical));
  const rom=romPath && read(romPath);
  const banks=check(a,m,rom);
  const result={deterministic:files,negative_cases:rejected,long_fixture:stall.pages.length,
      records:m.records.length,leaves:m.leaves,variants:m.variants,
      inputs:Object.keys(m.inputs).length,unused:m.unused,banks,
      manifest_sha256:sha(read(a,'codex.json')),rom_sha256:rom && sha(rom),
      hours_rules:vertical ? checkHours(m) : undefined};
  console.log(JSON.stringify(result,null,2));
} finally {rmSync(work,{recursive:true,force:true});}
