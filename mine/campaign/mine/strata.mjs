import {sheet,rand} from './press.mjs';

// Cross sections for the inspection lens. No bitmap is scaled. A palette
// of zero here means "inherit the stratum, or the surveyed ore colour".
export function strata(role,index){
  const a=sheet(24,24);
  const {dot:d,rect:b,line:l,poly:f,oval:o,lock,hatch:h}=a;
  const rng=rand(7183+index);
  function rock(){
    b(1,0,0,23,23);
    for(let i=0;i<17;i++){
      const x=rng(22)+1,y=rng(21)+1;
      d(i%4?2:0,x,y);if(!(i%4))d(2,x+1,y-1);
    }
    const faces=[
      [[1,13,6,8,13,6,17,2],[2,15,9,12,13,12,22,6],[6,21,10,18,16,17,21,12]],
      [[3,6,7,5,9,3,14,3],[3,18,9,12,18,10,21,7],[10,23,12,17,16,14,22,14]],
      [[8,0,10,4,17,6,22,9],[2,7,8,11,17,13,20,16],[5,17,12,20,16,20,20,22]],
      [[2,6,10,4,17,8,22,8],[5,12,13,10,17,13,23,11],[1,21,10,16,19,17,21,20]]
    ][index&3];
    for(let k=0;k<faces.length;k++){
      const line=faces[k],below=line.map((q,i)=>q+(i%2));
      l(0,...below);l(2,...line);
      if(k===1) {
        const [x,y]=line;
        l(0,line[2],line[3]+2,line[2]+(index&1?3:-3),line[3]+4);
        d(2,x+1,y-2);d(2,x+2,y-2);d(1,line[6]-1,line[7]+1);
      }
      if(k===0)l(1,line[2],line[3],line[4]-1,line[5]);
    }
    if(role.startsWith('SLATE_')) for(let n=0;n<3;n++){
      const y=n*5+7;
      l(0,4,y,8,y-1,15,y-3,18,y-3);l(2,7,y-2,12,y-3);
    }
    if(role.startsWith('VIOLET_')){
      l(0,6,7,11,10,14,6,17,9,15,12);l(2,12,9,14,7,16,9);d(3,13,10);
    }
    if(role.startsWith('IRON_')) {
      f(0,7,16,11,10,17,9,15,14,14,16);
      l(2,8,14,11,11,16,10,13,13,11,14);l(1,8,15,12,15,14,13);
    }
    if(role.startsWith('BEDDING')){
      const starts=[11,6,12,16,11],n='ABCD'.indexOf(role.at(-1));
      for(let x=0;x<24;x++) {
        const y=Math.round(starts[n]+x*(starts[n+1]-starts[n])/23);
        d(0,x,y+4);d(2,x,y);d(0,x,y+1);
        if(rng(4))d(2,x,y-1);if(rng(6)===1)d(3,x,y);
        if(rng(3))d(2,x,y+3);
      }
    }
    if(role.startsWith('LOAM')||role.startsWith('ROCK_CAP')){
      b(0,0,0,23,5);
      for(let x=0;x<24;x++){
        const y=3+rng(5);
        b(0,x,0,x,y);b(2,x,0,x,rng(3));d(3,x,0);d(2,x,y);
        if(x%5===0)l(0,x,4,x+2,y+3,x+1,y+8);
      }
      if(role.startsWith('LOAM'))for(let x of [4,11,18]){
        l(0,x,2,x-2,8,x-1,10,x-3,16);
        l(2,x,3,x-1,8,x,9,x+2,10);d(2,x-2,14);
      }
    }
    if(role.startsWith('SUBSOIL')){
      l(0,1,0,5,3,7,3,9,10,8,13,10,19);
      l(2,5,2,10,4,11,8,13,9);l(0,6,3,11,4,13,7);l(0,8,13,6,14,5,18);
    }
    if(role==='BEDROCK') {
      h(0,0,7,23,15,2);b(0,0,16,23,23);
    }
    if(role.startsWith('DIG_FACE')){
      f(0,0,0,5,0,9,5,5,8,7,11,4,15,7,18,6,23,0,23);
      l(2,5,0,9,5,6,9,7,12,4,15,7,18,6,23);
      l(3,6,1,8,4,7,6);l(3,5,16,7,18);l(2,6,8,11,5,17,6);
      l(0,7,9,12,7,17,7);d(3,13,6);d(3,7,11);
    }
  }
  function gem(x,y,w,t,tilt){
    f(0,x-w,y+2,x-w-1,y-t+4,x+tilt,y-t-1,x+w+1,y-t+3,x+w,y,x,y+3);
    f(2,x-w+1,y,x-w,y-t+4,x+tilt,y-t,x+w,y-t+4,x+w-1,y-1,x,y+2);
    f(1,x,y,x+tilt+1,y-t+3,x+w,y-t+4,x+w-1,y-1);
    l(3,x-w+1,y-1,x-w,y-t+4,x+tilt,y-t,x+tilt+1,y-t+3,x,y-t+4);
    d(2,x+w-2,y-2);d(3,x,y);
  }
  function ore(){
    rock();
    l(0,0,21,6,15,13,13,18,7,23,4);l(2,0,20,5,15,7,12,11,11);
    if(role.startsWith('IRONSTONE')) {
      for(let [x,y] of (role.at(-1)==='A'?[[5,8],[13,12],[17,18],[8,17],[19,6]]:[[4,15],[9,7],[15,11],[12,18],[20,15]])) {
        f(0,x-3,y+2,x-2,y-2,x,y-3,x+3,y-2,x+3,y+1,x,y+3);
        l(2,x-2,y+1,x-2,y-1,x,y-2,x+2,y-1,x+1,y+1,x-1,y+2);
        l(3,x-2,y,x,y-2,x+1,y-2);d(2,x,y);d(1,x+1,y);
      }
    } else if(role.startsWith('COPPER')||role.startsWith('CLEAVABLE')) {
      for(let [x,y] of [[0,17],[4,11],[14,8],[7,20]]){
        l(0,x,y+1,x+4,y-2,x+8,y-2,x+12,y-6);l(2,x,y,x+4,y-3,x+8,y-3,x+12,y-7);
        l(3,x+2,y-2,x+4,y-3,x+6,y-3);
      }
      gem(10,14,3,7,-1);gem(16,17,3,8,1);
      if(role.startsWith('CLEAVABLE'))l(0,6,2,11,8,9,13,15,19,14,23);
    } else {
      gem(7,16,4,9,-2);gem(17,16,4,10,2);gem(12,19,4,16,0);
      l(2,5,20,8,18,13,20,18,18,22,15);
      if(role==='FOXFIRE_GLINT') {
        l(3,13,2,13,9);b(3,10,5,16,5);d(3,11,4);d(3,14,6);
      }
      if(role.startsWith('FOXFIRE')){d(3,4,5);d(3,18,3);d(3,20,12)}
    }
  }
  if(/^(IRONSTONE|COPPER|CLEAVABLE|FOXFIRE|VIOLET_ORE)/.test(role))ore();
  else if(/^(SHALE|SLATE|IRON_|VIOLET|BEDDING|ROCK_CAP|BEDROCK|LOAM|SUBSOIL|DIG_FACE)/.test(role))rock();
  else if(role.includes('SHAFT') || role.includes('LIFT_HEAD') || role==='SURFACE_CABLE'){
    const head=role.includes('HEAD')||role==='SURFACE_CABLE',base=role.endsWith('_BASE');
    // The hanging chain is deliberately interrupted at every link.
    for(let y=0;y<24;y+=8){
      const side=((y>>3)+(role.endsWith('_A')?0:1))&1;
      const x=side?4:18;
      l(1,x,y,x+(side?10:-10),y+7);l(1,x,y+1,x+(side?10:-10),y+8);
      d(2,x,y+2);
    }
    for(let x of [1,19]){
      b(1,x,0,x+3,23);b(2,x,0,x,23);
      b(2,x+2,0,x+2,23);
      for(let y of [2,14]){
        b(1,x-1,y,x+4,y+2);b(2,x-1,y,x+4,y);d(3,x+1,y+1);
        b(0,x,y+3,x+3,y+3);
      }
    }
    if(role.includes('CABLE')){
      for(let y=0;y<24;y+=6){
        b(1,11,y,13,y+4);b(2,11,y,11,y+3);d(3,12,y+4);d(2,12,y+5);
      }
    }
    if(head||base){
      const y=head?0:17;
      b(1,0,y,23,y+6);b(2,0,y+1,23,y+1);b(0,0,y+5,23,y+6);
      for(let x=1;x<23;x+=5){b(0,x,y+2,x+2,y+4);d(3,x+1,y+3)}
      b(2,9,y+2,15,y+4);b(0,11,y+3,13,y+4);
      if(base)for(let x=0;x<24;x+=4){l(2,x,22,x+2,20);l(3,x+1,22,x+3,20)}
    }
    if(role==='SHAFT_FRONTIER'){
      b(0,0,6,23,23);b(2,0,6,23,6);b(1,0,7,23,18);
      for(let x=2;x<22;x+=5)d(2,x,8);
      for(let j=0;j<3;j++)l(j===0?3:2,6,10+j,11,14+j,12,14+j,17,10+j);
      b(2,0,19,23,20);b(1,0,21,23,21);
    }
  }else if(/^(GALLERY|RAIL|LAMP|BEAM|AIR|PIPE|RUBBLE|DEEP_HEAT|PLANT_)/.test(role)){
    const roof=role.includes('ROOF')||role.includes('LAMP')||role==='BEAM';
    const track=role.startsWith('RAIL')||role.includes('TRACK')||role.includes('SHARED');
    const fast=role.includes('FAST')||role.includes('SWITCH');
    const lamp=role.includes('LAMP');
    const boiler=role.includes('BOILER');
    if(role==='AIR')return a.tiles();
    if(role==='AIR_DUST'){d(1,5,8);d(1,13,20);d(1,19,11);return a.tiles()}
    for(let j=0;j<4;j++){
      const off=j%2?-5:0;
      for(let x=off;x<23;x+=10) {
        b(1,x+1,j*6,x+8,j*6+4);
        b(0,x+1,j*6+2,x+8,j*6+4);if(rng(3)===1)d(1,x+2,j*6+3);
      }
    }
    for(let x of [0,21]){
      b(1,x,0,x+2,23);b(2,x,0,x,23);
      for(let y of [1,16,21]){b(0,x,y,x+3,y);d(2,x+1,y+1)}
    }
    if(roof||role.startsWith('AIR_STRUT')){
      b(1,0,0,23,5);b(2,0,0,23,1);b(0,0,5,23,5);b(2,1,4,22,4);
      for(let x=1;x<23;x+=4)d(3,x,2);
      for(let j=0;j<3;j++){
        l(j===1?2:1,0,15+j,9,6+j);l(j===1?2:1,23,15+j,14,6+j);
      }
      if(role==='AIR_STRUT_CROSS')l(1,0,23,19,4,23,4);
      if(lamp) {
        b(0,9,5,14,10);b(2,11,4,12,11);
        f(1,4,22,9,12,14,12,19,22);h(2,7,17,16,21,2);
        b(0,7,10,16,18);b(2,8,11,15,17);b(3,9,12,14,16);
        b(1,7,10,16,10);b(2,6,11,17,11);b(1,7,18,16,18);
        b(2,11,12,11,16);d(3,8,16);b(3,9,19,14,19);
      }
      return a.tiles();
    }
    const surface=role.includes('SURFACE');
    if(surface)b(1,0,0,23,19);
    b(1,0,19,23,23);b(2,0,19,23,19);b(0,0,22,23,23);
    for(let i=2;i<23;i+=6)d(2,i,20);
    if(role.includes('LIT')){
      d(3,6,19);b(2,10,18,14,18);d(3,16,19);
      b(2,3,0,3,7);b(2,20,0,20,7);
    }
    if(boiler){
      // Wrought iron jacket, three bands, fire door and pressure dial.
      o(0,12,8,10,8);o(2,12,8,9,7);o(1,13,8,7,6);
      b(0,2,8,22,19);b(1,3,7,21,19);b(2,4,7,5,18);b(2,19,8,19,18);
      l(3,5,5,8,3,12,2);d(3,6,6);
      for(let y of [7,16,19]){
        b(0,2,y,22,y+1);b(2,3,y,21,y);
        for(let x=4;x<22;x+=5)d(3,x,y);
      }
      b(0,8,9,16,16);b(2,9,10,15,15);
      if(!role.includes('DISABLED')){
        b(3,10,11,14,14);b(2,11,11,11,14);b(1,13,10,13,14);d(3,9,13);
      }else b(0,9,11,14,14);
      o(0,13,5,3);o(3,13,5,2);l(0,13,5,14,4);
      b(0,1,3,3,12);b(2,1,4,1,11);
      lock(5,3,2,20,19);lock(3,8,3,15,14);
    }else if(role.includes('CAPACITOR')){
      for(let y of [3,8,13]){
        b(0,3,y-1,20,y+3);b(2,4,y,19,y+2);b(3,6,y,17,y);
        b(0,8,y+1,9,y+2);d(3,16,y+2);
      }
      lock(4,0,0,23,18);
    }else if(role.includes('TURRET')||role.includes('ARC')){
      b(1,0,13,23,18);b(2,2,14,21,15);
      for(let x=3;x<21;x+=5){d(3,x,15);d(0,x,16)}
    }else if(role==='RUBBLE'){
      for(let j=0;j<15;j++){
        let x=rng(24),y=rng(8)+11;
        o(0,x,y,3,2);b(1,x-2,y-1,x+2,y);d(2,x-1,y-1);
      }
    }else if(role==='DEEP_HEAT'){
      h(2,0,13,23,22,2);b(3,0,21,23,23);
      for(let x=1;x<21;x+=4)l(3,x,22,x+1,16+rng(5),x+2,21);
    }else if(role==='PIPE'){
      for(let y of [3,12]){b(2,0,y,23,y+4);b(3,0,y+1,23,y+1);b(1,11,y-1,14,y+5)}
    }else if(role.includes('CRANE')){
      b(0,8,0,15,19);b(2,10,0,10,19);b(1,11,0,14,19);
      for(let j=2;j<19;j+=5)l(3,10,j,13,j+2,10,j+4);
    }
    if(track){
      b(0,0,17,23,23);b(2,0,17,23,18);b(3,0,17,23,17);
      b(2,0,22,23,22);
      for(let x=1;x<24;x+=6){
        b(1,x,19,x+3,21);d(2,x,20);d(fast?3:1,x+2,20);
        if(fast){d(3,x+1,19);d(3,x+1,21)}
      }
      lock(3,0,16,23,23);
    }
  }else return null;
  return a.tiles();
}
