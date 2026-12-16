// Native 8px & 24px mines. Compose the larger industrial actors with their
// floor in ROM so they don't share the ten-sprites-per-line limit.
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs';
import {basename,join} from 'node:path';
import {atlas,decode} from './press.mjs';
import {overview,newCuts} from './overview.mjs';
import {settlement} from './yard.mjs';
import {panorama} from './panorama.mjs';
import {strata} from './strata.mjs';
import {stamp} from './stamps.mjs';
import {actors,inScene,profile,glint} from './actors.mjs';
import {weather} from './weather.mjs';

const target=process.argv[2]||'build/campaign';
const hours=basename(target)==='campaign-hours'||process.argv.includes('--hours');
const read=name=>readFileSync(join('src',name),'utf8');
const emit=(name,body)=>writeFileSync(join(target,'obj',name+'.c'),body);
mkdirSync(join(target,'obj'),{recursive:true});
emit('weather',weather());
emit('art_assets',overview(read('art_assets.c')));
emit('settlement_art',settlement(read('settlement_art.c')));

const text=read('zoom_assets.c'),header=read('zoom_assets.h');
const roles=kind=>Array.from(header.matchAll(new RegExp('^    ZOOM_'+kind+'_(\\w+),','gm')),m=>m[1]);
const parse=name=>Array.from(text.split(' '+name+'[')[1].split('};')[0].matchAll(/\{ (0x[\da-f]+|\d+)u, (\d+)u, (\d+)u \}/g),m=>m.slice(1).map(Number));
const pieces=parse('zoom_obj_pieces'),lookup=parse('zoom_obj_stamps');
const original=['a','b','c'].flatMap(name=>{
  const surface=read('zoom_patterns_'+name+'.c').split('patterns[] = {')[1].split('};')[0];
  return surface.trim().split('\n').map(line=>{
    let t=line.match(/0x[\da-f]{2}/g).map(Number);
    if(t.length!==16)throw Error('Broken pattern '+line);
    return t;
  });
});
const bg=atlas(2016),obj=atlas(1008);
const report={overview:newCuts,cells:[],objects:[],skyline:[]};
const hex=n=>'0x'+n.toString(16).padStart(4,'0')+'u';
const lines=values=>values.map(q=>'    { '+q.join(', ')+' },').join('\n');
const bgCells=roles('BG').map((name,n)=>{
  const cells=strata(name,n);
  if(!cells||cells.length!==9)throw Error('No 24x24 cell '+name);
  report.cells.push(name);
  return cells.map(({palette,pixels})=>hex(bg.add(pixels,palette)));
});
const names=roles('OBJ');
if(!pieces.length||lookup.length!==names.length)throw Error('Sprite dictionary');
const sprites=[],stamps=[];
lookup.forEach(([start,count],i)=>{
  const name=names[i],art=stamp(name);
  // Full-size hardware objects for the cursor, airborne actors and
  // effects. Do not export a compact fallback or duplicate the BG bodies.
  const retained=!inScene(name)&&!name.endsWith('_COMPACT')&&
    !(hours&&/^(FUNGUS|VINE|OOZE)_/.test(name));
  stamps.push([sprites.length+'u',(retained?count:0)+'u','255u']);
  if(!retained)return;
  if(art)report.objects.push(name);
  for(const [word,x,y] of pieces.slice(start,start+count)){
    const pixels=art ? art.read(x,y) : decode(original[word&2047],word);
    const bits=obj.add(pixels,(word>>11)&7);
    sprites.push([hex(bits),x+'u',y+'u']);
  }
});
// Full-height side poses keep a three-creature row plus two corners
// within ten hardware entries. Report the actual link indices for QA.
report.profiles={};
function extra(name,parts,palette){
  const i=stamps.length;
  if(!header.includes(name))throw Error('Missing OBJ role '+name);
  stamps.push([sprites.length+'u',parts.length+'u','255u']);
  for(const {x,y,pixels} of parts){
    if(!pixels.some(Boolean))throw Error('Empty OBJ part '+name);
    sprites.push([hex(obj.add(pixels,palette)),x+'u',y+'u']);
  }
  return i;
}
for (const [name,ids,palette] of [
  ['FUNGUS_0',[18,20],3],['FUNGUS_1',[19,21],3],
  ['VINE_0',[37],2],['VINE_1',[38],2],['OOZE_0',[39],5],['OOZE_1',[40],5],['HIT',[30],3]
]){
  if(hours&&name!=='HIT') {
    // The fixed role slots remain addressable by older editions.
    stamps.push([sprites.length+'u','0u','255u']);
    continue;
  }
  const art=profile(name),pieces=[];
  for(let y=0;y<24;y+=8)for(const x of [4,12])pieces.push({x,y,pixels:art.read(x,y)});
  const role=extra('PROFILE_'+name,pieces,palette);
  for(const i of ids)report.profiles[i]=role;
}
for(const name of ['CAGE','CRANE','TRUCK'])extra('GLINT_'+name,glint(name),2);
if(hours){
  const {hoursActorStamps,hoursActorHeader}=await import('../hours/actors.mjs');
  const packed=Object.fromEntries(hoursActorStamps.map(({name,parts})=>
    [name,parts.map(({x,y,pixels,palette})=>({x,y,packed:obj.add(pixels,palette)}))]));
  writeFileSync(join(target,'hours_actors.h'),hoursActorHeader(packed));
}
report.spritePieces=sprites.length;
report.cellPatterns=bg.data.length;
report.objectPatterns=obj.data.length;

const maps=[];
for(let stage=0;stage<3;stage++){
  const deck=[];
  let occupied=0;
  for(let step=0;step<3;step++){
    const art=panorama(stage,step);
    for(let y=0;y<15;y++){
      if(step && y!==6 && y!==7)continue;
      const row=art.slice(y*60,y*60+60).map(t=>bg.add(t.pixels,t.palette));
      deck.push(row);
    }
  }
  // Bound the resident background before an overlapping pan.
  for(let x=0;x<=40;x++){
    const visible=deck.slice(0,15).flatMap(row=>row.slice(x,x+20).map(t=>t&2047));
    occupied=Math.max(occupied,new Set(visible).size);
  }
  if(occupied>300)throw Error('No margin for panning');
  report.skyline.push({stage,occupied});
  maps.push(deck);
}
const stars=[];
for(let i=0;i<4;i++){
  const points=Array(64).fill(0);
  points[9+i*11]=3;points[46-i*3]=1;
  stars.push(bg.add(points,6));
}
report.actors=actors(bg,bgCells.length);
const extraRoles=new Map();
if(hours){
  const {machineOverviewHeader,machineDetail,machineDetailHeader}=await import('../hours/machines.mjs');
  const {hoursCells,stoneOverviewHeader}=await import('../hours/strata.mjs');
  const machinery=machineDetail(bg,report.actors);
  const crane=report.actors.length;
  report.actors.push({name:'HOURS_CRANE',tile:160+crane,role:bgCells.length+crane,patterns:machinery.crane});
  writeFileSync(join(target,'hours_machinery.h'),machineOverviewHeader()+machineDetailHeader(machinery));
  writeFileSync(join(target,'stone_art.h'),stoneOverviewHeader());
  const first=bgCells.length+report.actors.length;
  report.stone=hoursCells.map(({id,name,pixels},i)=>{
    if(id<100||id>=157||extraRoles.has(id)||pixels.length!==9)throw Error('Invalid stone role '+name);
    const role=first+i;
    if(role>=256)throw Error('Background role table overflow');
    extraRoles.set(id,role);
    return {id,name,role,patterns:pixels.map(({pixels,palette})=>bg.add(pixels,palette))};
  });
}
const ids=report.actors.map(q=>'    BODY_'+q.name+'='+q.tile).join(',\n');
writeFileSync(join(target,'actors.h'),'/* Generated by campaign/mine/export.mjs */\nenum {\n'+ids+'\n};\n');
for(const {patterns} of report.actors)bgCells.push(patterns.map(hex));
if(hours)for(const {patterns} of report.stone)bgCells.push(patterns.map(hex));
report.backgroundPatterns=bg.data.length;
const comment='/* Generated from the native drawings in campaign/mine. */\n';
let terrain=comment+'#include "zoom_assets.h"\n';
terrain+='static const ZoomTile maps[3][19][60]={\n';
terrain+=maps.map(deck=>'  {\n'+lines(deck.map(row=>row.map(hex)))+'\n  },').join('\n')+'\n};\n';
terrain+='static const ZoomTile stars[4]={'+stars.map(hex).join(',')+'};\n';
terrain+=readFileSync(new URL('./elevation.inc',import.meta.url),'utf8');
emit('elevation',terrain);

let sheet=text.slice(0,text.indexOf('const ZoomTile zoom_bg_cells'));
if(hours){
  let index=0;
  sheet=sheet.replace(/ZOOM_BG_[A-Z0-9_]+(?=,)/g,name=>{
    const role=extraRoles.get(index++);
    return role===undefined ? name : role;
  });
  if(index!==160)throw Error('Unexpected base background role count');
}
sheet=sheet.replace('zoom_bg_roles[160]','zoom_bg_roles[]').replace('};','    '+report.actors.map(q=>q.role).join(',')+'\n};');
sheet+='const ZoomTile zoom_bg_cells[][9]={\n'+lines(bgCells)+'\n};\n';
sheet+=text.slice(text.indexOf('const uint8_t zoom_obj_roles'),text.indexOf('const ZoomObjRole zoom_obj_stamps'));
sheet+='const ZoomObjRole zoom_obj_stamps[ZOOM_OBJ_ROLE_COUNT]={\n'+lines(stamps)+'\n};\n';
sheet+='const ZoomObjPiece zoom_obj_pieces[]={\n'+lines(sprites)+'\n};\n';
sheet+='void zoom_upload_bg_pattern(uint16_t pattern,uint8_t tile,uint8_t bank) MINE_BANKED\n{\n'+
       '    if(pattern<1008u) zoom_patterns_a_write(pattern,tile,bank);\n'+
       '    else zoom_patterns_b_write(pattern-1008u,tile,bank);\n}\n'+
       'void zoom_upload_obj_pattern(uint16_t pattern,uint8_t tile) MINE_BANKED\n{\n'+
       '    zoom_patterns_c_write(pattern,tile,2);\n}\n';
emit('zoom_assets',sheet.replace(/^\/\*.*\*\//,comment));
for(const [key,patterns] of [['a',bg.data.slice(0,1008)],['b',bg.data.slice(1008)],['c',obj.data]]){
  const writer=read('zoom_patterns_'+key+'.c');
  const entry=writer.indexOf('void zoom_patterns_'+key+'_write');
  if(entry<0 || !patterns.length)throw Error(key);
  const body=comment+'#include "zoom_assets.h"\n#include "hal.h"\n'+
    'static const uint8_t patterns[]={\n'+patterns.map(row=>'    '+row.join(',')+',').join('\n')+'\n};\n'+
    writer.slice(entry,writer.indexOf('\n}',entry)+2)+'\n';
  emit('zoom_patterns_'+key,body);
}
writeFileSync(join(target,'atlas.json'),JSON.stringify(report,null,2)+'\n');
console.log(report.backgroundPatterns,'BG patterns and',report.objectPatterns,'sprite patterns');
