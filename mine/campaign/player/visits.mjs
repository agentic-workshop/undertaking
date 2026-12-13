// Package optional controller-earned visits with the same compiled offline
// player. This reads the exact player and its 6x8 type, never the game model.
// Never emit a second copy of the emulator, cartridge or in-game controls.
import {readFileSync, writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
import {parseArgs} from 'node:util';
import assert from 'node:assert/strict';

const {values:{build,visits,output,freight}}=parseArgs({options:{
  freight:{type:'boolean',default:false},
  build:{type:'string',default:'build/campaign'},visits:{type:'string'},output:{type:'string'}
}});
assert(visits && output, 'Specify --visits DIR and --output FILE');
const digest=bytes=>createHash('sha256').update(bytes).digest('hex');
const primary=readFileSync(join(build,'Undertaking.html'),'utf8');
const rom=readFileSync(join(build,'undertaking.gbc'));
const stamp=digest(rom);
assert(primary.includes('<meta name="rom-sha256" content="'+stamp+'">'));
assert(primary.includes("const rom=decode('"+rom.toString('base64')+"')"));
const source=readFileSync(join(build,'face.h'),'utf8');
const width=source.match(/advance\[\] = \{([^}]+)\}/)[1].match(/\d+/g).map(Number);
const glyph=[...source.split('face[][8][8]')[1].matchAll(/\{\{([\d,]+)\}/g)]
  .map(m=>m[1].split(',').map(Number));
assert(width.length===93 && glyph.length===93 && glyph.every(a=>a.length===8));

// Four lines per note, measured against the real advances before packaging.
const scenes=[
  ['lamps','Council by gaslight',[
    'Gas burns on two streets.',
    'Votes cost $4 less here.',
    'Win a third supporter for $10.'
  ]],
  ['junction','The missing link',[
    'Idle wagons at Dove Relay.',
    'Lay rail back to Saint Orra',
    'for $20 to restore freight.'
  ]],
  ['rents','Harrow Avenue',[
    'Smoke rises. No rent comes.',
    'Canvass at the Glassworks',
    'to bring back $1 a shift.'
  ]],
  ['pit','Nine Bells',[
    'Two galleries are working.',
    'A third waits in the dark.',
    'Sink the shaft for $9.'
  ]],
  ['surplus','The glut',[
    'Two trains fill the warehouse.',
    'Sell 23 Cinder at $6 each.',
    'Keep five for the furnaces.'
  ]],
  ['election','The eve of the vote',[
    'Three wards back your House.',
    'Take a Seal to the Council.',
    'Stand for Lord Provost.'
  ]]
];
const tasks={lamps:'Canvass at C4 for $10.',junction:'Sign the $20 link.',
  rents:'Canvass at D5 for $10.',pit:'Sink the shaft for $9.',
  surplus:'Sell 23 sacks for $138.',election:'Stand for Lord Provost.'};
if(freight){
  scenes.unshift(['freight','The sixth bell',[
    'Two panes. One night train.',
    'Take $36 or back the ward',
    'for $12 and one supporter.'
  ]]);
  tasks.freight='Sponsor the Glassworks.';
}
const entries=scenes.map(([slug,title,lines])=>{
  const load=ext=>readFileSync(join(visits,slug+'.'+ext));
  const meta=JSON.parse(load('json')), png=load('png'), sav=load('sav');
  assert.equal(meta.slug,slug);
  assert.equal(meta.rom_sha256,stamp,slug);
  assert.equal(meta.boots.at(-1).save_sha256,meta.save_sha256,slug);
  assert(/^[A-F0-9]{4}$/.test(meta.seed));
  assert([...meta.preview,...meta.action].every(k=>['up','down','left','right','a','b','select','start','a+b'].includes(k)));
  assert.equal(sav.length,8192);
  assert.equal(meta.save_sha256,digest(sav));
  assert.equal(png.readUInt32BE(16),160);
  assert.equal(png.readUInt32BE(20),144);
  assert.equal(meta.image_sha256,digest(png));
  for(const line of [title,tasks[slug],...lines]) {
    const px=[...line].reduce((x,c)=>x+width[c.charCodeAt(0)-32],-1);
    assert(px<=150,slug+' exceeds 150 pixels at '+px+' px: '+line);
  }
  const {seed,turn,cash,preview,action,goal}=meta;
  assert(preview.length>=2 && preview[0]==='a' && preview[1]==='a',slug);
  return {slug,title,lines,task:tasks[slug],seed,turn,cash,preview,action,goal,
    image:png.toString('base64'),data:sav.toString('base64')};
});
const specimen=readFileSync(new URL('visiting.js',import.meta.url),'utf8');
const payload=JSON.stringify({entries,glyph,width,source:digest(primary)}).replaceAll('<','\\u003c');
function splice(s,where,into) {
  const pieces=s.split(where);
  assert.equal(pieces.length,2,'Expected one player insertion point for '+where);
  return pieces.join(into);
}
// The session runs inside a private lexical scope. Its only store is a
// fresh in-memory map, even on a shared origin with a signed House.
// Reuse the stock journal parser, export button, RAM bridge, and boot path.
let html=splice(primary,'<title>Undertaking · Saint Orra</title>',
  '<title>Undertaking · Saved shifts</title><meta name="player-sha256" content="'+digest(primary)+'">');
html=splice(html,'const $=id=>document.getElementById(id);',
  '(function(localStorage){\nconst $=id=>document.getElementById(id);\n'+
  'const visitor='+payload+';\n'+specimen);
html=splice(html,"storageKey='undertaking.journal.'","storageKey='undertaking.visit.'");
html=splice(html,"function journalLabel(){","function journalLabel(){\n  if(visitLabel())return;");
html=splice(html,'  boot(archive);','  await pickShift(screen);\n  release();\n  boot(archive);');
html=splice(html,'start().catch(failure);',`start().catch(failure);
})((()=>{
  const copies=new Map();
  return {getItem:key=>copies.get(key)??null, setItem:(key,value)=>copies.set(key,value)};
})());`);
assert.equal((html.match(/const rom=decode\('/g)||[]).length,1);
writeFileSync(output,html);
console.log('Packed',entries.length,'visits ·',stamp,'·',digest(html));
