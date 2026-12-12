import {sheet,bgr,rand,rgb,background,atlas} from './press.mjs';

// The skyline's zero ink is changed on LCD scanlines in the game. The
// three solid inks are shadow, mist and reflected furnace light. They
// yield their slot to foxfire only once the sky has scrolled out of view.
const hours=[
  ['1a1026','783458','ffbe68','662858','c65065','ff9864','ffcc73'],
  ['191027','603059','fc8867','302047','653159','c5415e','ff7d55'],
  ['100c23','323053','ed985d','0e0d26','1d1c44','353364','595370'],
  ['18102a','593352','f4a062','3c315a','714975','da6a77','ffb879'],
  ['1a1026','783458','ffbe68','662858','c65065','ff9864','ffcc73']
].map(h=>h.map(rgb));
const mix=(a,b,t)=>a.map((c,i)=>Math.round((1-t)*c+t*b[i]));
export function light(phase,step,ramp=hours) {
  const shades=ramp[phase].map((c,i)=>mix(c,ramp[phase+1][i],step/48));
  for(let j=0;j<10;j++){
    const k=j*3/9;
    shades.push(mix(shades[3+Math.floor(k)],shades[3+Math.ceil(k)],k%1));
  }
  return [...shades.slice(0,3),...shades.slice(-10)].map(([r,g,b])=>(r>>3)+((g>>3)<<5)+((b>>3)<<10));
}

const K=25,S=26,A=27,H=24,V=9,U=10,M=11,Z=17,N=18,Q=19,D=13,B=14,G=15,R=21,J=22,F=23;
const ref=background.map(p=>p.map(rgb));
ref[6]=[rgb('d25760'),...hours[0].slice(0,3)];
const pens=ref.map(p=>ref.flat().map(([r,g,b])=>{
  let closest=Infinity,index;
  p.forEach(([x,y,z],n)=>{
    const error=3*(r-x)**2+5*(g-y)**2+2*(b-z)**2;
    if(error<closest){closest=error;index=n}
  });
  return [index,closest];
}));
export function split(scene) {
  const {w,forced,read}=scene;
  return Array.from(forced,(palette,index)=>{
    const x=index%(w>>3),y=Math.floor(index/(w>>3));
    const src=read(x*8,y*8);
    if(palette<0){
      let loss=Infinity;
      const hasSky=src.includes(H);
      if(hasSky)palette=6;
      else for(let option of [1,2,3,4,5,7]) {
        let cost=0;
        for(let p of src)cost+=pens[option][p][1];
        if(cost<loss){palette=option;loss=cost}
      }
    }
    return {palette,pixels:src.map(p=>pens[palette][p][0])};
  });
}

export function yard(stage,shift=0) {
  const a=sheet(160,40);
  const {dot:d,rect:b,line:l,poly:f,oval:o,lock,hatch:h}=a;
  const rng=rand(715);
  b(H,0,0,159,39);
  for(let [x,y,n] of [[2,6,13],[24,3,14],[57,9,9],[70,4,5],[92,7,14],[120,1,12],[144,8,16],[108,13,8]]){
    x-=shift;
    b(S,x,y,x+n,y);b(S,x+4,y-1,x+n-2,y-1);
    b(H,x+6,y,x+n-3,y);d(A,x+2,y+1);
  }
  for(let [x,y,w] of [[1,11,13],[18,16,11],[36,8,17],[51,14,11],[62,11,16],[78,17,11],[103,13,19],[127,10,22],[143,13,19],[157,7,11]]){
    f(S,x-w,28,x,y,x+w,28);
    l(K,x-w+2,29,x,y+1,x-4,y+9,x-2,y+7);
    l(H,x-6,y+7,x-1,y+1,x-2,y+5,x+1,y+3,x+3,y+6,x+5,y+6);
    l(A,x-4,y+4,x,y,x+2,y+3,x+4,y+4);
    l(K,x+2,y+5,x+5,y+10,x+7,y+10);
    l(K,x+1,y+8,x,y+10,x-3,y+12);
    d(K,x-3,y+9);d(H,x+7,y+9);d(S,x-5,y+3);
    l(S,x-1,y+4,x,y+1,x+2,y+5);
    d(H,x+5,y+6);
  }
  for(let x=-4;x<166;x+=3) {
    const y=20+rng(10);
    b(K,x,y,x+2,37);d(S,x+1,y+2);d(S,x+2,y+4);
    if(rng(4)===0) b(K,x+1,y-5,x+1,y);
  }
  function house(x,y,w,t,ink){
    const top=y-t;
    b(8,x-1,top,x+w,y);b(ink?D:Z,x+1,top,x+w-2,y-1);
    b(ink?B:N,x+1,top,x+1,y-1);
    f(K,x-2,top,x+2,top-5,x+w-3,top-5,x+w+1,top);
    f(ink?R:U,x,top-1,x+2,top-4,x+w-4,top-4,x+w-1,top-1);
    l(S,x,top-2,x+3,top-5,x+w-4,top-5);
    b(K,x-1,top,x+w,top+1);b(ink?B:M,x,top,x+w-1,top);
    for(let j=top+5;j<y-1;j+=5)b(ink?B:U,x+1,j,x+w-2,j);
    for(let xx=x+3;xx<x+w-3;xx+=4){
      b(K,xx,top-3,xx+1,top-1);d(B,xx,top-2);
      for(let q=top+3;q<y-1;q+=5){
        b(K,xx-1,q-1,xx+1,q+2);b(G,xx,q,xx,q+1);d(B,xx+1,q);
      }
    }
    b(K,x-1,y,x+w,y);
  }
  function chimney(x,y){
    b(K,x-2,y,x+2,31);b(D,x-1,y,x+1,31);b(B,x-1,y+1,x-1,29);
    for(let k=y+4;k<26;k+=5)b(K,x-2,k,x+2,k);
    b(K,x-3,y,x+3,y+1);b(A,x-2,y,x+1,y);
  }
  // The oldest wing of the washing house stands to the west. The
  // facades grow into the escarpment as research reaches the pit.
  if(stage>0){house(5,33,23,12,0);chimney(14,8);house(121,32,19,9,0)}
  if(stage>1){chimney(31,4);chimney(102,6);chimney(126,9);house(3,36,26,18,1)}
  house(21,37,24,stage?13:9,1);house(45,37,13,10,0);
  house(133,37,23,stage===2?15:8,1);
  chimney(68,stage?11:19);
  if(stage===2){
    o(K,16,16,7);o(B,16,16,6);o(K,16,16,5);o(G,16,16,4);
    l(K,16,13,16,16,18,17);b(K,13,24,19,36);b(G,15,25,16,35);
  }else{
    for(let x of [1,5,10,16]) {
      const j=stage?18:14;
      l(K,x,34-j,x-4,34,x+4,34,x,34-j);b(K,x-1,25,x+1,36);
    }
  }
  // Cast lattice and the suspended shaft aligned to cell 10.
  for(let dx of [-1,1]){
    l(K,84+dx*3,9,84+dx*16,37);l(K,84+dx*4,10,84+dx*17,37);
    l(K,84+dx*2,9,84+dx*12,36);l(S,84+dx*3,12,84+dx*14,36);
    for(let j=0;j<4;j++)l(K,84+dx*(4+2*j),14+5*j,84+dx*(7+2*j),17+5*j);
  }
  for(let y of [15,23,30]){
    let w=y>>1;
    b(K,84-w,y,84+w,y+1);b(B,85-w,y,82+w,y);d(A,85-w,y);
  }
  l(K,48,21,83,4,86,6,86,31);l(K,56,27,82,16,82,32);
  b(K,83,14,83,31);d(G,90,19);
  o(K,84,10,7);o(A,84,10,6);o(K,84,10,5);
  for(let j=-1;j<=1;j++){l(S,84-5,10+4*j,84+5,10-4*j);l(S,84-4*j,5,84+4*j,15)}
  o(K,84,10,2);o(A,84,10,1);d(G,83,4);
  // Crane, above the hook at column 15.
  b(K,94,15,127,18);b(S,95,15,125,15);b(B,95,18,126,18);
  for(let x=96;x<125;x+=4)l(B,x,17,x+2,15);
  b(K,94,18,98,37);b(B,95,18,95,37);
  l(K,96,31,109,17);l(B,97,31,110,17);l(K,95,14,104,10,123,14);
  b(K,124,16,124,28);l(K,125,26,126,28,124,30,122,29);
  b(K,0,37,159,39);b(B,0,37,159,37);
  for(let x=1;x<160;x+=5){d(D,x,38);d(B,x+rng(2),39)}
  for(let x of [19,57,73,99,137,157]){
    b(K,x,30,x,36);b(K,x-1,28,x+1,30);b(A,x,28,x,29);d(G,x,35);
  }
  for(let x of [6,12,22,43,57,101,141,154]) {
    d(B,x,31);d(D,x-1,34);d(D,x+2,35);d(B,x+3,36);
  }
  for(let x=23;x<42;x+=4){b(D,x,27,x,34);d(B,x,30)}
  b(B,20,35,43,35);b(D,44,35,57,35);b(D,134,35,153,35);
  l(B,84,16,78,26,89,30);l(B,84,17,91,26,79,30);
  for(let x=96;x<125;x+=4){d(A,x,16);d(S,x,18)}
  b(N,95,22,95,35);l(N,97,32,106,23);d(A,108,20);
  b(S,123,19,123,28);d(A,124,29);
  lock(3,22,25,41,34);lock(3,139,29,153,36);
  if(stage===2)lock(3,13,14,19,17);
  return split(a);
}

export function settlement(template) {
  let out='#include "settlement_art.h"\n';
  const entries=[];
  for(let i=0;i<3;i++){
    const book=atlas(220,false);
    const base=yard(i);
    const ids=base.map(t=>book.add(t.pixels));
    const attr=base.map(t=>t.palette);
    let relief=[];
    for(let k=1;k<=4;k++){
      const change=[];
      yard(i,k).forEach((t,j)=>{
        if(j<20*k || attr[j]!==6 || t.palette!==6)return;
        const id=book.add(t.pixels);
        if(id!==ids[j])change.push(j,id);
      });
      change.push(255);
      out+='static const uint8_t wind_'+i+'_'+k+'[]={'+change.join(',')+'};\n';
      relief.push('wind_'+i+'_'+k);
    }
    // 160..255, then 106..127 in VRAM bank 1. Keep 8..15 for the moth.
    if(book.data.length>118)throw Error('Yard '+i+' needs '+book.data.length+' of 118 patterns');
    while(book.data.length<96)book.data.push(book.data[0]);
    const n=book.data.length;
    out+='static const uint8_t yard_'+i+'[]={\n'+book.data.map(t=>'    '+t.join(',')+',').join('\n')+'\n};\n';
    out+='static const uint8_t ids_'+i+'[]={'+ids.join(',')+'};\n';
    out+='static const uint8_t attrs_'+i+'[]={'+attr.join(',')+'};\n';
    entries.push('    {'+n+',yard_'+i+',ids_'+i+',{'+relief.join(',')+'},attrs_'+i+'}');
  }
  out+='const SettlementArt settlement_art[3]={\n'+entries.join(',\n')+'\n};\n';
  out+='const uint16_t settlement_sky_colors[4][SETTLEMENT_LIGHT_STEPS][3u+HAL_SKY_BANDS]={\n';
  for(let i=0;i<4;i++){
    out+='  {\n';
    for(let j=0;j<48;j++)out+='    {'+light(i,j).join(',')+'},\n';
    out+='  },\n';
  }
  out+='};\nconst uint16_t settlement_sky_obj_palette[4]={0,'+['ffedb0','b2eff7','73557e'].map(bgr).join(',')+'};\n';
  return out+template.slice(template.indexOf('const uint8_t settlement_sky_obj_tiles'));
}
