// Assemble native, transparent 8px cells at LCD coordinates. The body of a
// machine is part of the field BG at 3x. Its mask lifts only the authored
// machinery, keeping the true ore grade, orientation and per-tile lighting.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {actors} from '../../mine/actors.mjs';
import {overview} from '../../mine/overview.mjs';
import {atlas,background,bgr,decode,foreground} from '../../mine/press.mjs';
import {stamp} from '../../mine/stamps.mjs';
import {strata} from '../../mine/strata.mjs';
import {captionSlots} from '../pages/layout.mjs';
import {specimens,icons} from './plates.mjs';
import {badges,emblem} from './badges.mjs';
import {formula,isGood,sample} from './goods.mjs';

const read=path=>readFileSync(new URL('../../../'+path,import.meta.url),'utf8');
const source=overview(read('src/art_assets.c'));
const bg=background.map(r=>r.map(bgr));
const fg=foreground.map(r=>r.map(bgr));
const small=new Map();
for(const [,bytes,key] of source.matchAll(/((?:0x[0-9a-f]{2},\s*){16})\/\* (\w+) \*\//gi)){
  const pixels=decode(bytes.match(/0x[0-9a-f]{2}/gi).map(Number));
  small.set(key,pixels);
}
const zoom=read('src/zoom_assets.h');
const roles=Array.from(zoom.matchAll(/^    ZOOM_BG_(\w+),/gm),m=>m[1]);
const scene=atlas(1008),bodies=actors(scene,116);
const hardware=new Map(bodies.map(b=>[b.name,b]));
const cartridge=read('campaign/crossing.inc');
function table(name,size){
  const s=cartridge.split(' '+name+'['+size+'] = {')[1].split('};')[0];
  const data=s.match(/\d+/g).map(Number);
  assert.equal(data.length,size,name);
  return data;
}
const inks=table('passage_palettes',20);
function train(){
  const stock=table('passage_train',480);
  return table('passage_train_inks',30).map((r,i)=>({
    x:i%10*8,y:Math.floor(i/10)*8,
    source:'passage_train.'+i,pixels:decode(stock.slice(i*16,i*16+16)),
    palette:inks.slice((r-3)*4,(r-2)*4)
  }));
}

// These pairs come from render.c, campaign/actors.c and zoom_assets.c.
// An ordinary drill west of the shaft faces right. G3 ore uses the
// underground ramp here. Surface examples use G2, before sky highlights.
const legend={
  drill:['PLANT_DRILL_RUNNING_0_OBJ','DRILL_R0',fg[4]],
  heavy:['PLANT_HEAVY_DRILL_RUNNING_0_OBJ','DRILL_R0',fg[5]],
  iron:['CART_G1','CART_LOAD_LOW',fg[0]],
  cart:['CART_EMPTY','CART',fg[0]],
  ore:['CART_G2','CART_LOAD_HIGH',fg[5]],
  rich:['CART_G3','CART_LOAD_HIGH',fg[5]],
  cage:['CAGE_EMPTY','LIFT_L',fg[0]],
  lift:['CAGE_G2','LIFT_CARGO',fg[0]],
  loaded:['CAGE_G3','LIFT_CARGO',fg[0]],
  crane:['CRANE_G2','CRANE_LOAD',fg[0]],
  truck:['TRUCK_EMPTY','TRUCK',fg[0]],
  freight:['TRUCK_G2','TRUCK',fg[0]],
  fungus:['FUNGUS_0','ENEMY_R0',fg[3]],
  vine:['VINE_0','VINE0',fg[2]],
  ooze:['OOZE_0','OOZE0',fg[5]],
  boiler:['PLANT_BOILER_GALLERY','BOILER_L',bg[5]],
  lamp:['GALLERY_LAMP','GALLERY_LAMP',bg[3]],
  rail:['RAIL_LIT','RAIL_LIT',bg[3]],
  fast:['RAIL_SWITCH','RAIL_SWITCH',bg[3]],
  worker:['WORKER_0','WORKER_R0',fg[4]],
};
const arrangements={
  ROUTE:['ore','lift','crane'],CART:['cart','rich'],CAGE:['cage','loaded'],
  DRILL:['drill','heavy'],CRANE:['crane','freight'],TRUCK:['truck','freight'],
  THREATS:['fungus','vine','ooze'],RAIL:['rail','fast'],BOILER:['boiler','lamp'],
  LAMP:['lamp','rail'],GALLERY:['lamp','rail','drill'],
};
const meters=['CASH','ORE','CREW','THREAT','POWER','CLOCK','ARROW','WORK'];
const badgeNames={
  TILL:'ICON_CASH',ORE:'ICON_ORE',CREW:'ICON_CREW',THREATS:'ICON_THREAT',
  STEAM:'ICON_POWER',FUEL:'ICON_CLOCK',DEPTH:'ICON_ARROW',TRUCK:'TRUCK',
  WARNING:'HUD_WARNING',WORKER:'WORKER_R0',DRILL:'DRILL_R0',CART:'CART_LOAD_HIGH',
  CAGE:'LIFT_CARGO',CRANE:'CRANE_LOAD',FREIGHT:'CART_LOAD_LOW',RAIL:'RAIL_LIT',
  LAMP:'GALLERY_LAMP',BOILER:'BOILER_L',FUNGUS:'ENEMY_R0',VINE:'VINE0',
  OOZE:'OOZE0',FOXFIRE:'ORE_FOXFIRE',
};
const portraits={
  FUNGUS:'fungus',THREATS:'fungus',VINE:'vine',OOZE:'ooze',WORKER:'worker',
  CREW:'worker',STEAM:'boiler',DRILL:'drill',CART:'rich',FREIGHT:'lift',
  CAGE:'lift',CRANE:'crane',TRUCK:'freight',BOILER:'boiler',RAIL:'rail',
  LAMP:'lamp',ORE:'iron',FOXFIRE:'rich',
};

function mark(source,palette,x,y){
  assert(small.has(source),'No compact field glyph '+source);
  return {source,palette,x,y,pixels:small.get(source)};
}
function pose(name,ink,x,y){
  const body=hardware.get(name),role=roles.indexOf(name);
  const parts=role>=0?strata(name,role):null;
  const art=body||parts?null:stamp(name);
  assert(body||parts||art,'No detailed field pose '+name);
  const out=[];
  for(let i=0;i<9;i++){
    const u=i%3*8,v=Math.floor(i/3)*8;
    let palette,pixels;
    if(body){
      const word=body.patterns[i];
      const tile=decode(scene.data[word&2047],word);
      pixels=tile.map((p,k)=>body.mask[v+(k>>3)][u+k%8]==='1'?p:0);
      palette=bg[(word>>11)&7];
    }else if(parts){
      pixels=parts[i].pixels;
      palette=parts[i].palette?bg[parts[i].palette]:ink;
    }else{
      pixels=art.read(u,v);
      palette=ink;
    }
    if(pixels.some(Boolean))out.push({x:x+u,y:y+v,pixels,palette,source:name+'.'+i});
  }
  return out;
}

export function figures(key,phase=0){
  assert(Object.hasOwn(specimens,key),'Unknown specimen '+key);
  if(key==='NONE')return [];
  const {labels,compact}=specimens[key],slots=captionSlots(labels,compact);
  if(isGood(key))return formula(labels,slots);
  if(key==='TRAIN')return train().map(o=>({...o,x:o.x+40,y:o.y+60}));
  if(key==='WARNINGS')return slots.flatMap(({mid},i)=>[
    mark('FRAMED_ICON_'+meters[i?3:0],bg[7],mid-8,68),mark('HUD_WARNING',bg[5],mid,68)
  ]);
  if(key==='GAUGES_TOP'||key==='GAUGES_BASE')return slots.map(({mid},i)=>
    mark('FRAMED_ICON_'+meters[(key==='GAUGES_TOP'?0:4)+i],bg[7],mid-4,68)
  );
  assert.equal(arrangements[key]?.length,slots.length,'Unmapped specimen '+key);
  return slots.flatMap(({mid,iconX,row},i)=>{
    let [body,icon,ink]=legend[arrangements[key][i]];
    if(phase&&(key==='DRILL'||key==='THREATS')){
      body=body.replace('_0','_1');
      icon=icon.replace('0','1');
    }
    return [...pose(body,ink,mid-12,60),mark(icon,ink,iconX,row*8)];
  });
}

// Palette zero stays resident with the House pointer. Directory marks
// use this enamel and a single mint ramp. The four other OBJ ramps are
// two alternating pairs for the detailed preview.
const enamel=[0,0x1022,0x36ff,0x6bff];
export function badge(key){
  assert(Object.hasOwn(icons,key),'Unknown directory mark '+key);
  const palette=['FOXFIRE','VINE','CAGE','LAMP','THREATS','OOZE','RESEARCH','TRAVEL','SALT','GLASS','TONIC'].includes(key)?fg[2]:enamel;
  if(badgeNames[key])return mark(badgeNames[key],palette,0,0);
  const pixels=badges[key];
  assert(pixels,'Missing badge '+key);
  return {source:key,x:0,y:0,pixels,palette};
}

export function preview(key){
  assert(Object.hasOwn(icons,key),'Unknown directory portrait '+key);
  if(isGood(key))return sample(key,123,86);
  if(portraits[key]){
    const [body,,ink]=legend[portraits[key]];
    return pose(body,ink,111,74);
  }
  if(key==='NONE')return [];
  return emblem(key).map(({pixels,palette},i)=>({
    x:111+i%3*8,y:74+Math.floor(i/3)*8,pixels,palette,source:key+'.'+i,
  })).filter(o=>o.pixels.some(Boolean));
}
export function directory(keys,focus,aside=true){
  assert(keys.length<=8&&focus>=0&&focus<keys.length);
  const marks=keys.map((key,i)=>({...badge(key),x:13,y:64+i*8}));
  return aside?marks.concat(preview(keys[focus])):marks;
}
