// Pair genuine cartridge journals with a menu in the existing offline player.
// Neither the emulator nor the ROM knows about this opening selector.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync} from 'node:fs';
import {join,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {parseArgs} from 'node:util';

const here=fileURLToPath(new URL('.',import.meta.url));
const root=resolve(here,'../../../..');
const {values:{native,output,build}}=parseArgs({options:{
  native:{type:'string'},output:{type:'string',default:resolve(here,'../Saved-shifts.html')},
  build:{type:'string',default:resolve(root,'mine/build/campaign-trial')}
}});
assert(native,'Use --native with the directory produced by native.py');
const text=path=>readFileSync(path,'utf8');
const hash=data=>createHash('sha256').update(data).digest('hex');
const nativeRuns=JSON.parse(text(join(native,'native.json')));
const player=text(join(build,'Undertaking.html'));
const rom=readFileSync(join(build,'undertaking.gbc'));
assert.equal(hash(rom),nativeRuns.rom);
assert(player.includes('const rom=decode(\''+rom.toString('base64')+'\')'));
assert(player.includes('<meta name="rom-sha256" content="'+nativeRuns.rom+'">'));
const face=text(join(build,'face.h'));
const widths=face.match(/advance\[\] = \{([^}]+)\}/)[1].match(/\d+/g).map(Number);
const glyphs=[...face.split('face[][8][8]')[1].matchAll(/\{\{([\d,]+)\}/g)]
  .map(m=>m[1].split(',').map(Number));
assert(widths.length===93 && glyphs.length===93 && glyphs.every(r=>r.length===8));
const decisions=JSON.parse(text(join(here,'decisions.json')));
for(const choice of decisions){
  for(const line of [...choice.story,...choice.short,...choice.other??[],choice.title]){
    const x=[...line].reduce((n,c)=>n+widths[c.charCodeAt(0)-32],-1);
    assert(x<=(line===choice.title?132:148),line+' needs '+x+' px');
  }
  choice.visits=choice.labels.map((label,index)=>{
    const slug=choice.id+(index?'-control':'');
    const run=nativeRuns.visits[slug];
    const {seed,turn,cash}=run.captures.restored;
    const image=readFileSync(join(native,slug,choice.art+'.png'));
    const data=readFileSync(resolve(here,'../..',run.path));
    assert.equal(hash(image),run.captures[choice.art].sha256);
    assert.equal(image.readUInt32BE(16),160);
    assert.equal(image.readUInt32BE(20),144);
    assert.equal(data.length,8192);
    assert.equal(hash(data),run.source_sha256);
    return {slug,label,seed,turn,cash,rules:run.rules,
      data:data.toString('base64'),image:image.toString('base64')};
  });
}
assert.equal(Object.keys(nativeRuns.visits).length,2*decisions.length);
let html=player;
function replace(needle,insert){
  const halves=html.split(needle);
  assert.equal(halves.length,2,'Missing player seam '+needle.slice(0,50));
  html=halves.join(insert);
}
function between(a,b,insert){
  const left=html.indexOf(a),right=html.indexOf(b,left+1);
  assert(left>=0 && right>left);
  replace(html.slice(left,right),insert+'\n');
}
replace('<title>Undertaking · Balance Trials</title>',
  '<title>Undertaking · Saved shifts</title><meta name="player-sha256" content="'+hash(player)+'">');
replace('</svg>Balance Trials</h1>','</svg>Saved shifts</h1>');
between('  <h3>Trial terms</h3>','  <div class="file-actions">',text(join(here,'guide.html')));
replace('</style>',text(join(here,'guide.css'))+'\n</style>');
const json=JSON.stringify({decisions,widths,glyphs}).replaceAll('<','\\u003c');
replace("const $=id=>document.getElementById(id);",
  '(function(localStorage){\nconst $=id=>document.getElementById(id);\n'+
  'const specimen='+json+';\n'+text(join(here,'pairs.js')));
between('function journalLabel(){','function keep(bytes){','function journalLabel(){ pairLabel() }');
replace('  boot(archive);','  await choosePair(screen);\n  boot(archive);');
replace('start().catch(failure);','start().catch(failure);\n})(new class {\n'+
  '  #files=new Map();\n  getItem(key){return this.#files.get(key)??null}\n'+
  '  setItem(key,value){this.#files.set(key,value)}\n}());');
writeFileSync(output,html);
console.log('Packed',decisions.length,'pairs, ROM',hash(rom),'player',hash(html));
