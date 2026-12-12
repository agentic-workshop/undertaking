import {sheet} from './press.mjs';

// Full 24px drawings. Export the cell-aligned actors into the map and
// keep only freely moving bodies, effects and the cursor in OAM.
export function stamp(role){
  if(role.endsWith('_COMPACT'))return null;
  const a=sheet(24,24),{dot:d,rect:b,line:l,poly:f,oval:o,hatch:h}=a;
  const grade=Number(role.match(/_G([123])$/)?.[1]||0);
  const fast=role.includes('FAST'),t=role.includes('_1')?1:0;
  function wheel(x,y,r=3){
    o(1,x,y,r);o(2,x,y,r-1);o(1,x,y,r-2);d(3,x,y-1);
    d(3,x-1,y-r+1);d(2,x+1,y);
  }
  function cargo(x,y){
    if(!grade)return;
    for(let n=0;n<3;n++) {
      const u=x-5+n*5,v=y-(n===1?2:0);
      if(grade===1){o(1,u,v,4,3);o(2,u,v,3,2);b(3,u-2,v-1,u,v-1);d(1,u+1,v+1)}
      else {
        const r=grade===3?7:5;
        f(1,u-3,v+1,u-2,v-r+2,u,v-r,u+3,v-4,u+2,v+3);
        l(3,u-2,v,u-1,v-r+3,u,v-r+2,u+1,v-2);
        b(2,u,v-2,u+2,v+2);d(3,u+1,v+2);
      }
    }
  }
  if(role.startsWith('CAGE_')) {
    const hard=role.includes('ARMOURED'),broken=role.includes('DISABLED');
    l(1,2,5,10,1,13,1,21,5);l(2,3,5,10,2,13,2,20,5);
    b(1,10,0,13,3);d(3,11,1);d(3,12,1);
    for(let x of [2,18]) {
      b(1,x,5,x+3,21);b(2,x+1,6,x+1,20);b(3,x+1,7,x+1,9);
      if(hard)b(2,x+2,5,x+2,21);
    }
    for(let y of [4,18]) {
      b(1,1,y,22,y+4);b(2,2,y+1,21,y+2);
      b(3,4,y+1,19,y+1);for(let x=3;x<=20;x+=4)d(1,x,y+2);
    }
    if(!broken){
      for(let x=7;x<=16;x+=3){
        b(1,x,8,x+1,17);b(2,x,8,x,17);
        if(hard)b(2,x+1,9,x+1,15);
      }
      if(hard){
        for(let x of [4,18]) {
          b(3,x,9,x,15);d(1,x,12);d(3,x+1,8);
        }
        l(3,4,4,9,2);l(2,14,2,19,4);
      }
      cargo(12,15);b(2,4,17,19,17);
      if(grade===1) {l(3,6,14,9,12,11,13);d(3,14,13);d(1,7,16);d(1,16,16)}
      if(grade===2) {l(3,6,16,8,11,10,15);l(3,11,14,13,10,15,13)}
      for(let x=3;x<22;x+=4)d(3,x,21);
      b(1,9,5,14,9);b(3,10,5,13,7);d(2,11,6);
    }else{
      l(2,5,8,18,16);l(2,18,8,5,16);l(3,5,9,17,17);l(3,17,9,5,17);
      b(0,11,4,13,6);d(3,13,8);
    }
  } else if(role.startsWith('CART_')){
    cargo(12,8);
    f(1,1,8,22,8,20,17,16,20,5,19);
    f(2,3,10,20,10,18,16,6,16);
    b(3,2,9,22,9);b(1,4,12,19,12);
    for(let x=6;x<20;x+=5){b(1,x,10,x,16);d(3,x+1,11);d(1,x+2,15)}
    b(2,3,17,20,17);b(3,4,16,18,16);wheel(7,19);wheel(17,19);
    if(grade){d(3,4,9);d(3,5,5);d(3,15,7);d(3,17,6)}
    if(fast){l(3,7,13,9,14,7,15);l(3,11,13,13,14,11,15)}
  } else if(role.startsWith('TRUCK_')){
    b(1,1,13,23,20);b(2,3,15,22,17);wheel(6,20);wheel(18,20);
    b(3,1,16,22,16);
    if(role.endsWith('_REAR')){
      b(1,2,6,22,14);b(2,4,7,20,12);
      for(let i=5;i<=20;i+=5)b(1,i,7,i+1,13);
    }else{
      cargo(8,11);b(1,10,3,21,18);b(2,11,4,19,15);
      b(1,8,3,22,5);b(3,10,3,20,3);b(1,12,6,19,11);b(3,13,6,18,10);
      b(1,15,6,15,10);b(2,19,11,22,14);d(3,22,12);
      b(3,11,13,18,13);b(1,12,14,20,14);d(3,21,12);d(3,11,5);d(3,11,6);
      b(1,1,10,9,15);b(2,2,11,9,13);b(3,1,10,9,10);d(3,3,12);d(3,7,12);
    }
  } else if(role.startsWith('CRANE_')){
    b(1,10,0,13,6);b(2,11,0,11,5);l(3,5,10,11,5,18,10);
    cargo(12,11);
    b(1,3,11,20,20);b(2,4,12,19,18);b(3,5,12,18,12);
    for(let x of [6,15])b(1,x,12,x+1,18);
    l(3,7,17,13,13);d(3,18,16);
  } else if(role.includes('DRILL')&&role.endsWith('_OBJ')){
    const heavy=role.includes('HEAVY'),spent=role.includes('EXHAUSTED');
    b(1,3,2,9,17);b(2,5,3,8,16);b(3,4,3,4,14);
    for(let y=4;y<17;y+=4){b(1,4,y,9,y);d(2,5,y+1)}
    b(1,8,3,15,8);b(2,10,4,14,6);b(3,10,4,14,4);
    b(1,2,13,21,18);b(2,2,14,19,16);b(1,1,17,22,19);
    b(3,3,17,19,17);d(2,11,18);d(2,13,18);
    wheel(9,11,5);wheel(17,13,4);
    d(3,10+t,10);d(3,16-t,14);
    // The flywheel index swings between two spokes. A hot cap catches
    // the shaft light on the opposite side of each running cylinder.
    l(3,5,10,6,8,8,7);l(2,7,13,10,13,12,11);
    d(3,8+t,11);d(2,11-t,9);d(3,17+t,13);
    l(3,14,12,16,10,18,10);d(3,19,15);
    b(3,5,2,8,2);l(3,5,4,6,4);b(3,3,15,4,15);
    if(heavy){b(1,1,8,4,14);b(3,1,10,3,11);b(2,17,8,21,10);b(3,17,8,20,8);l(3,10,5,14,5,17,8)}
    if(!spent) {
      for(let x of heavy?[7,14]:[11]) {
        b(1,x,18,x+4,21);b(2,x+1,18,x+3,22);d(3,x+2,22+t);
        l(3,x+t,21,x+2+t,19);
      }
      if(role.includes('RUNNING'))d(3,t?4:19,22);
    }else l(2,8,21,15,21);
  } else if(role.startsWith('WORKER')){
    const y=t;
    b(1,5,10,14,16);o(1,10,6+y,5,5);b(2,6,3+y,13,5+y);
    b(3,8,2+y,11,3+y);b(2,4,5+y,15,5+y);b(3,12,3+y,14,4+y);
    b(2,9,7+y,14,9+y);b(3,11,8+y,13,10+y);d(1,12,7+y);
    b(2,6,11+y,11,16);b(3,7,12+y,8,15+y);b(1,5,16,13,17);
    b(1,5+t,18,8+t,22);b(1,10-t,18,13-t,22);
    b(2,5+t,21,8+t,21);b(2,10-t,21,13-t,21);
    l(2,11,12,14,14,17,11-t*3);d(3,16,11-t*3);
    d(1,13,8+y);b(3,5,5+y,10,5+y);l(3,10,14,11,16,13,16);d(2,13,18);d(3,9,12);
  } else if(role.startsWith('FUNGUS')){
    f(1,4,20,9,13,8,8,17,7,16,14,21,22,12,19,8,22);
    f(2,8,18,10,12,15,11,14,16,17,19,12,17);
    o(1,12,8-t,10,6);o(2,12,8-t,9,5);o(1,13,10-t,8,3);
    for(let x of [6,9,13,17])d(3,x,5-t+(x%3));
    b(3,10,9-t,11,11-t);b(3,15,9-t,16,11-t);
    l(2,4,11,3,15+t,1,16+t);l(2,19,10,22,14-t,21,17-t);
    l(3,6,19,9,17,11,18);d(3,16,19);
  } else if(role.startsWith('VINE')){
    for(let v of [0,2,4]){
      l(1,1+v,21,10+v,15,8+v,10,12+v,5,15+v,6);
      l(2,2+v,20,11+v,15,9+v,10,13+v,5,16+v,6);
    }
    o(1,15+t,6,6,5);o(2,15+t,6,5,4);o(1,16+t,6,4,2);
    b(3,14+t,6,19+t,6);d(1,16+t,6);d(3,17+t,5);
    l(3,11,11,9,13,7,12,6,10);l(2,13,15,15,18,21,19+t,22,21);
    l(2,8,18,11,20,15,21,18,20);
  } else if(role.startsWith('OOZE')){
    o(1,11,18,11,5);o(1,13,14+t,7,5);
    o(2,11,18,10,4);o(2,13,15+t,6,5);
    o(1,12,17,8,3);o(3,13+t,17,5,2);o(1,14+t,17,1,2);
    l(3,8,14,11,11+t,13,11+t);d(3,5,17);d(3,18,13);
    o(2,5+t,10,1);d(3,5+t,9);
  } else return null;
  return a;
}
