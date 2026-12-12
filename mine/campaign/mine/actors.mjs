// A working pit can fill a row with more than ten 8px OBJ pieces. Its
// cell-aligned actors therefore use the native CGB background. Each variant
// includes its floor, so drawing a wheel never erases a piece of its rail.
import {sheet} from './press.mjs';
import {stamp} from './stamps.mjs';

const tracks=['','_TRACK','_FAST'];
const bodies=[
  'PLANT_DRILL_OBJ', 'PLANT_DRILL_RUNNING_0_OBJ', 'PLANT_DRILL_RUNNING_1_OBJ',
  'PLANT_DRILL_EXHAUSTED_OBJ', 'PLANT_HEAVY_DRILL_OBJ',
  'PLANT_HEAVY_DRILL_RUNNING_0_OBJ','PLANT_HEAVY_DRILL_RUNNING_1_OBJ',
  'PLANT_HEAVY_DRILL_EXHAUSTED_OBJ',
  'PLANT_TURRET','PLANT_TURRET_RISING','PLANT_TURRET_RAISED','PLANT_TURRET_FIRE',
  'PLANT_ARC','PLANT_ARC_RISING','PLANT_ARC_RAISED','PLANT_ARC_FIRE'
];
export const inScene=name=>/^(PLANT_|CART_|CAGE_|WORKER_|TRUCK_|CRANE_)/.test(name);

// Clockwork sentries. The arc machine has a blue-white eye, a fluted
// base and an isolated spark that beats in time with its rising mask.
function sentry(name) {
  const a=sheet(24,24),{dot:d,rect:b,line:l,oval:o}=a;
  const arc=name.startsWith('PLANT_ARC');
  const y=name.endsWith('RISING') ? 8 : name.endsWith('RAISED') || name.endsWith('FIRE') ? 5 : 10;
  b(1,2,17,20,20);b(2,3,17,19,18);b(3,4,17,12,17);
  for(let x of [4,15]){
    b(1,x,14,x+3,20);b(2,x,15,x,17);d(3,x,15);d(2,x+2,19);
  }
  b(1,6,y+1,16,16);b(2,7,y+1,8,15);
  for(let v=y+2;v<17;v+=3){b(2,6,v,15,v);d(3,7,v)}
  o(1,10,y,7,6);o(2,10,y,6,5);o(1,11,y+1,5,4);
  l(3,5,y-2,8,y-4,11,y-4);d(3,5,y-1);
  if(arc){
    o(2,11,y,4);o(3,11,y,2);d(1,12,y);
    l(1,14,y-4,20,y-4,21,y-3,21,y+3,19,y+4,15,y+4);
    l(2,16,y-3,19,y-3,20,y-2);l(2,20,y+2,19,y+3,16,y+3);
    l(3,14,y,17,y-2,17,y+1,20,y);d(3,22,y-2);
  }else{
    b(1,11,y-2,22,y+2);b(2,12,y-1,21,y);b(3,13,y-1,17,y-1);
    b(2,19,y-2,20,y+2);d(3,20,y-2);
    o(2,9,y+1,3);o(1,9,y+1,2);d(3,8,y);
  }
  if(name.endsWith('FIRE')){l(3,22,y-3,22,y+3);b(3,20,y,23,y)}
  return a;
}

function paint(name,track){
  const art=stamp(name) || sentry(name);
  const cage=name.startsWith('CAGE'), cart=name.startsWith('CART');
  const truck=name.startsWith('TRUCK'), crane=name.startsWith('CRANE'), worker=name.startsWith('WORKER');
  const arc=name.startsWith('PLANT_ARC');
  const liftY=cart||truck ? -1 : 0;
  const body=sheet(24,24), {dot:d,rect:b,line:l}=body;
  const mask=Array.from({length:24},()=>Array(24).fill('0'));
  if(cage){
    for(let x of [0,22]){b(1,x,0,x+1,23);d(2,x,7);d(2,x,18)}
    l(1,1,0,22,23);l(1,1,23,22,0);
  }else{
    for(let x of [0,21]){
      b(1,x,0,x+2,23);b(2,x,0,x,23);
      for(let y of [1,16,21]){b(0,x,y,x+3,y);d(2,x+1,y+1)}
    }
    for(let x of [4,14]){b(1,x,0,x+6,0);b(1,x,5,x+6,5)}
    b(1,0,19,23,23);b(2,0,19,23,19);b(0,0,22,23,23);
    if(track||cart){
      b(0,0,17,23,23);b(2,0,18,23,18);b(3,0,17,23,17);
      b(2,0,22,23,22);
      for(let x=1;x<24;x+=6){
        b(1,x,19,x+3,21);d(2,x,20);
        if(track===2||name.includes('FAST')){d(3,x+2,20);d(3,x+1,19);d(3,x+1,21)}
      }
    }
    if(worker){
      b(0,3,0,8,18);b(2,5,0,5,18);b(1,6,0,7,18);
      for(let j=2;j<18;j+=5)l(3,5,j,7,j+2,5,j+4);
    }
    if(crane){b(1,10,0,13,3);b(2,11,0,11,2)}
  }
  for(let y=0;y<24;y++)for(let x=0;x<24;x++){
    let shade=art.ink[y*24+x],v=y+liftY;
    if(shade&&v>=0){d(shade,x,v);mask[v][x]='1'}
  }
  const tiles=body.tiles();
  tiles.forEach((p,i)=>{
    const top=i<6;
    if(cage)p.palette=name.includes('DISABLED')?5:name.includes('ARMOURED')?4:0;
    else if(arc)p.palette=top?6:4;
    else if(name.includes('HEAVY'))p.palette=top?6:0;
    else if(name.includes('TURRET'))p.palette=top?5:0;
    else if(worker||truck)p.palette=top?0:4;
    else if(cart)p.palette=top?0:4;
    else p.palette=0;
    if(!name.includes('DISABLED')&&top&&(!truck||i%3===0)){
      if(cage&&i<3)p.palette=i===1?0:4;
      if(!cage||i>=3) {
        if(name.endsWith('_G1'))p.palette=0;
        if(name.endsWith('_G2'))p.palette=4;
        if(name.endsWith('_G3'))p.palette=6;
      }
    }
  });
  return {tiles,mask:mask.map(row=>row.join(''))};
}

export function actors(bg, start){
  const result=[];
  function add(name,track=0) {
    const {tiles,mask}=paint(name,track);
    const id=result.length;
    if(id>=96 || id+start>=256)throw Error('Actor table overflow');
    const patterns=tiles.map(({pixels,palette})=>bg.add(pixels,palette));
    result.push({name:name+tracks[track],tile:160+id,role:start+id,patterns,mask});
  }
  for(let track=0;track<3;track++)for(const name of bodies)add(name,track);
  for(const type of ['CAGE','CAGE_ARMOURED','CAGE_DISABLED','CAGE_ARMOURED_DISABLED','CART','CART_FAST','CRANE','TRUCK']){
    for(let i=0;i<=3;i++)add(i ? type+'_G'+i : type.includes('DISABLED')?type:type+'_EMPTY');
  }
  add('WORKER_0');add('WORKER_1');
  return result;
}

// When three creatures stand abreast, one turns to face the others.
// At full 24px height this leaves both corners of the reticle visible.
export function profile(name){
  const a=sheet(24,24),{dot:d,rect:b,oval:o,poly:f,line:l}=a;
  const t=name.endsWith('_1')?1:0;
  if(name.includes('FUNGUS')){
    f(1,5,22,8,12,16,10,18,22,13,19,10,23);
    f(2,8,20,10,14,15,12,15,19,12,17);
    o(1,12,8-t,7,7);o(2,12,8-t,6,6);
    o(1,13,10-t,5,4);o(3,14,10-t,2,3);d(1,15,10-t);
    l(3,5,10,8,5,11,4);d(3,11,7);d(3,16,5-t);d(3,18,8);
    l(2,6,12,4,15+t,4,18);l(3,17,14,19,18-t);
  }else if(name.includes('VINE')){
    for(const p of [0,3,6]){
      l(1,4+p,23,10+p,17,7+p,11,11+p,5);
      l(2,5+p,22,11+p,17,8+p,11,12+p,5);
    }
    o(1,13+t,7,5,6);o(2,13+t,7,4,5);o(1,14+t,7,3,3);
    b(3,11+t,7,17+t,7);d(1,15+t,7);
    l(2,9,10,5,8,5,5);l(3,13,18,17,19,19,22-t);d(3,15,3);
  }else if(name.includes('OOZE')){
    o(1,11,18,7,5);o(1,13,12+t,6,7);
    o(2,11,18,6,4);o(2,13,12+t,5,6);
    o(1,13,14+t,4,3);b(3,14,13+t,17,14+t);
    l(3,9,11+t,12,8+t,15,9+t);l(1,5,20,9,18,12,20,17,17);
    d(3,6,7+t);o(2,10,3+t,1);
  }else{
    for(let i=0;i<8;i++){
      l(2,11,12,4+i*2,1+(i%3));l(3,11,13,4+i*2,22-(i%3));d(3,5+i,13);
    }
    b(3,5,10,18,12);
  }
  return a;
}

// Palette 6 on the upper map is re-lit by the sky interrupt. Keep the
// glint of the ore on its own luminous OBJ ink through the final handoff.
export function glint(name) {
  const art=stamp(name+'_G3'), truck=name==='TRUCK';
  const pieces=[];
  for(let x=truck?1:4;x<=(truck?1:12);x+=8){
    const y=name==='CAGE'?8:truck?2:4;
    const pixels=art.read(x,y+(truck?1:0)).map((v,i)=>v===3?3:
      v===2 && (!truck||i<48) ? 2 : 0);
    pieces.push({x,y,pixels});
  }
  return pieces;
}
