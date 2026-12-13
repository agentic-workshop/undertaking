import {page,random} from './pens.mjs';

export const plates=['pit','desk','lab','mill','chapel','rail','crown','peak',
                     'paper','cave','exchange','dock','shore','express'];

export function plate(which){
  const motif=which===plates.length ? 'road' : plates[which];
  const a=page(5,[
    '2e1938 833556 d35b5c ffb673', // sunset
    '100d20 321d38 5c3453 9b566d', // velvet
    '160f21 55283c a75444 ffb752', // brass in shade
    '100d20 2c2645 574a77 9a8097', // slate
    '120f22 324459 628094 a7c2bf', // blued steel
    '100c20 194044 00bd98 a4ffbe', // the seam
    '140c20 52204a e73978 ffceb7'  // the debtor
  ]);
  const {dot:d,box:b,line:l,plane:f,oval:o,stamp:s,hatch:h,lock,cel}=a;
  const rng=random(1901+which);
  const K=8,V=9,P=10,L=11,C=13,B=14,G=15,U=17,S=18,Y=19,Z=21,N=22,Q=23,D=25,T=26,J=27,
        R=29,F=30,H=31,A=2,W=3;
  function sunset(sun=48){
    b(5,0,0,159,23);b(6,0,7,159,18);b(7,0,16,159,21);
    h(6,0,4,159,6,3);h(7,0,13,159,15,3);
    for(let i=0;i<25;i++){
      const x=rng(163)-5,y=rng(16),w=rng(18)+4;
      b(5,x,y,x+w,y);b(5,x+4,y-1,x+(w>>1),y);b(6,x+5,y+1,x+w-2,y+1);d(7,x+4,y+2);
    }
    o(7,sun,11,9);o(W,sun,11,7);b(6,sun-9,10,sun-4,10);b(6,sun+2,14,sun+10,14);
    lock(1,sun-3,8,sun+2,14);
    for(let x=-10;x<170;x+=9){
      const y=8+rng(12);
      f(P,x-13,25,x,y,x+12,25);l(5,x-7,y+10,x,y,x+4,y+6);
      l(6,x,y,x+1,y+5,x+4,y+9);
    }
    b(V,0,24,159,39);
    for(let x=-6;x<161;x+=6){
      const y=19+rng(9);
      f(V,x-6,30,x,y,x+11,29);l(L,x-1,y+2,x+2,y+2);
    }
  }
  function clouds(x,y){
    for(let i=0;i<8;i++){
      const cx=x-i*3,cy=y-(i>>1)*2;
      o(V,cx,cy,2+(i>>1),1+(i>>2));b(P,cx-1,cy+1,cx+3,cy+1);
      d(C,cx+1,cy-1);
    }
  }
  function stack(x,y,h){
    f(K,x-4,y,x-2,y-h,x+1,y-h,x+3,y);
    b(C,x-1,y-h+1,x+1,y-1);b(B,x-1,y-h+1,x-1,y-2);
    for(let j=y-h+4;j<=y;j+=5)b(K,x-2,j,x+1,j);
    b(K,x-3,y-h-2,x+2,y-h);b(B,x-3,y-h-1,x+1,y-h-1);
    clouds(x,y-h-3);
  }
  function row(x,y,w,h,slate=false){
    b(K,x,y-h,x+w,y);b(slate?U:C,x+1,y-h,x+w-2,y-1);
    f(K,x-2,y-h,x+2,y-h-5,x+w-4,y-h-5,x+w+1,y-h);
    f(S,x,y-h,x+3,y-h-4,x+w-5,y-h-4,x+w-2,y-h);
    b(K,x-1,y-h,x+w,y-h+1);b(slate?Y:B,x,y-h+1,x+w-2,y-h+1);
    for(let i=x+2;i<x+w-3;i+=4){
      b(U,i,y-h-3,i+1,y-h-1);d(L,i,y-h-2);
      for(let j=y-h+3;j<y-2;j+=5) {
        b(K,i,j,i+2,j+3);b((j+i)%3?G:S,i+1,j,i+1,j+1);d(B,i,j);
      }
    }
    b(K,x-1,y-1,x+w,y);b(C,x+1,y-1,x+w-1,y-1);
  }
  function wheel(x,y,r,metal=false){
    const shade=metal?Z:C,edge=metal?N:B,light=metal?Q:A;
    o(K,x,y,r+2);o(shade,x,y,r+1);o(edge,x,y,r);o(light,x,y,r-1);
    o(K,x,y,r-2);
    for(let n=0;n<16;n++){
      const dx=Math.round(Math.cos(n*Math.PI/8)*(r-2)),dy=Math.round(Math.sin(n*Math.PI/8)*(r-2));
      l(shade,x,y,x+dx,y+dy);d(edge,x+dx,y+dy);
    }
    o(shade,x,y,4);o(K,x,y,3);o(light,x,y,2);o(K,x,y,1);
    l(light,x-r,y-1,x-r+1,y-(r>>1),x-2,y-r,x+3,y-r);d(W,x-2,y-r);
  }
  function skyline(){
    b(U,0,29,159,39);
    for(let x=-3;x<162;x+=11) row(x,34,12,6+rng(10),true);
  }
  function pine(x,y,h){
    for(let j=0;j<h;j+=3){
      l(K,x,y-h+j,x-(j>>2)-2,y-h+j+5,x,y-h+j+3,x+(j>>2)+2,y-h+j+5);
      b(K,x-(j>>2),y-h+j+2,x+(j>>2),y-h+j+4);
      d(S,x-1-(j>>2),y-h+j+4);
    }
  }
  function stars(){
    b(U,0,0,159,31);b(S,0,13,159,27);h(S,0,9,159,12,3);
    for(let i=0;i<90;i++)d(i%5?Y:Q,rng(160),rng(18));
    o(Y,33,11,10);o(Q,33,11,8);o(U,37,8,7);
    for(let i=0;i<42;i++){const x=rng(160);b(U,x,18+rng(5),x+rng(27),24)}
    for(let x=-10;x<170;x+=7)pine(x,29,5+rng(13));
    b(K,0,30,159,39);
  }
  function stone(){
    for(let j=0;j<8;j++)for(let x=(j&1)*9-16;x<160;x+=17){
      const y=j*6;b(V,x,y,x+15,y+4);b(P,x,y,x+14,y);
      b(U,x+1,y+3,x+13,y+4);d(L,x+1,y+1);
      b(K,x+3,y+5,x+14,y+5);
    }
  }
  function column(x){
    b(K,x-4,0,x+6,39);b(P,x-2,0,x+3,39);b(V,x+1,0,x+3,39);
    b(B,x-3,0,x-3,39);
    for(let y of [1,4,31,35]){b(K,x-6,y,x+6,y+2);b(B,x-5,y,x+4,y);d(A,x-4,y)}
  }
  function flame(x,y,cold=false){
    const edge=cold?T:A,inside=cold?J:W;
    f(edge,x-3,y,x-4,y-4,x,y-7,x+2,y-12,x+2,y-7,x+4,y-3,x+2,y);
    l(inside,x-1,y-1,x-1,y-4,x+1,y-7,x,y-2,x+2,y-4);d(edge,x+1,y-14);
  }
  function skyFlecks(){
    for(let i=0;i<72;i++){
      const x=rng(160),y=28+rng(12);b(rng(4)?C:G,x,y,x+rng(2),y);
    }
    cel(1,()=>{b(A,18,30,20,30);d(W,62,29);d(W,121,33);d(G,144,31)});
    cel(2,()=>{d(A,36,34);b(C,95,31,98,31);d(W,110,27)});
  }
  function belt(){
    b(K,0,33,159,39);b(B,0,34,159,34);
    for(let i=0;i<160;i+=5){b(C,i,36,i+2,37);d(B,i+1,36)}
    l(P,0,38,159,38);
  }

  switch(motif){
  case 'pit': {
    sunset(110);
    stack(37,32,19);stack(48,33,24);row(4,35,25,10,true);row(28,34,35,12);
    row(119,32,29,8);stack(151,34,21);
    f(K,60,34,83,6,90,7,104,34,99,34,86,12,69,34);
    l(B,61,34,83,7,102,34);l(S,66,34,84,8,99,34);
    for(let j=0;j<3;j++) {
      let y=16+6*j,x=78-j*5;
      b(K,x,y,92+j*3,y+2);b(B,x,y,91+j*3,y);
      l(K,x+1,y+2,x+6,y+6);
    }
    l(K,42,22,84,4,84,34);l(K,49,22,84,6,90,34);
    b(K,76,10,96,12);b(A,78,10,93,10);wheel(86,10,7,true);
    b(K,82,23,91,31);b(A,83,24,89,25);b(B,84,26,88,30);
    for(let i=84;i<=88;i+=2)b(K,i,26,i,30);
    for(let x of [7,61,124,146]){b(K,x,26,x+1,35);b(G,x,24,x+1,25);d(W,x,24)}
    belt();skyFlecks();
    cel(4,()=>{d(Q,84,8);d(N,87,12);d(K,83,9);d(W,88,6)});
    break;
  }
  case 'mill':
    stone();stack(21,36,25);
    for(let i=35;i<149;i+=25){
      o(K,i,16,11);o(C,i,16,9);o(B,i,16,7);b(K,i-11,16,i+11,33);
      b(B,i-7,15,i+7,31);h(A,i-6,17,i+6,22,2);b(A,i-6,23,i+6,30);
      flame(i,28);b(K,i-6,14,i+6,15);b(C,i-2,8,i-1,28);
    }
    for(let x of [1,72,155])column(x);
    wheel(30,28,16);wheel(129,14,15,true);wheel(104,34,12);
    l(K,31,28,76,30,122,10);l(B,32,26,76,28,123,8);belt();
    cel(1,()=>{for(let i=49;i<91;i+=4){d(W,i,21+(i%3));d(A,i+1,18)}});
    cel(2,()=>{b(K,28,16,32,16);d(G,36,15);d(G,25,17)});
    break;
  case 'rail':
  case 'express': {
    const evening=motif==='express';
    if(evening) sunset(127);else {stars();stone()}
    if(evening){
      for(let x=0;x<160;x+=19) {
        o(K,x,40,11);o(C,x,40,9);o(V,x,40,7);
      }
      l(K,0,8,38,14,74,13,127,5,159,11);
      for(let x of [8,44,128,152]){b(K,x,5,x+1,32);b(K,x-3,8,x+4,9);d(G,x+2,7)}
    }
    f(K,61,28,64,19,68,18,73,15,81,16,86,20,89,20,89,29);
    b(C,64,22,87,27);b(B,64,21,87,22);b(K,64,25,86,25);
    for(let x=68;x<86;x+=6){o(K,x,30,3);o(B,x,30,1);d(K,x,30)}
    for(let x=150;x>=64;x-=30) {
      b(K,x,15,x+29,31);b(C,x+1,17,x+28,27);b(B,x+2,18,x+26,18);
      for(let i=x+3;i<=x+26;i+=4){b(K,i,19,i+2,24);b(G,i,20,i+1,22);d(W,i,20)}
      b(A,x+2,26,x+28,26);
      for(let i of [x+4,x+25]){o(K,i,30,3);o(S,i,30,1)}
    }
    clouds(32,8);clouds(25,6);
    b(K,29,11,34,21);b(K,27,10,36,12);b(B,28,11,34,11);
    b(K,20,18,63,29);o(K,24,24,6);b(Z,25,19,57,25);
    b(N,27,20,52,21);b(S,29,23,55,23);
    for(let x of [32,39,47])b(K,x,18,x+1,25);
    b(K,50,14,63,25);b(B,49,14,63,14);b(A,52,16,58,20);b(K,55,15,55,21);
    for(let x of [29,40,51,59]){o(K,x,29,4);o(B,x,29,3);o(K,x,29,2);d(A,x,29)}
    l(Y,27,30,55,30);b(B,18,24,22,25);b(W,18,20,20,22);
    f(15,3,28,17,23,17,21,4,23);b(K,0,33,159,34);b(B,0,33,159,33);
    if(!evening){column(17);column(138);wheel(122,14,18);wheel(95,31,12,true);wheel(148,33,10,true)}
    cel(1,()=>{l(K,27,30,55,30);l(N,30,28,55,28);d(W,18,21)});
    cel(2,()=>{b(P,16,4,23,5);b(V,11,1,21,3);d(S,25,6)});
    break;
  }
  case 'desk':
  case 'paper': {
    const ledger=motif==='desk';
    stone();
    for(let x=1;x<160;){
      const w=rng(8)+5,y=rng(8),red=rng(2);
      b(K,x,y,x+w,27);b(red?C:U,x+1,y+1,x+w-2,26);
      l(red?B:S,x+1,y+2,x+1,24);
      for(let v of [y+3,y+5,19])b(red?G:L,x+1,v,x+w-2,v);
      x+=w;
    }
    b(K,0,24,159,39);b(C,0,26,159,28);
    for(let x=1;x<160;x+=5) b(V,x,33+rng(4),x+rng(18),37);
    // A calfskin book, hand-ruled across the spine.
    f(K,39,19,116,18,130,37,26,37);
    f(C,40,18,79,16,113,17,126,36,29,36);
    f(B,42,17,57,14,77,16,78,34,55,32,31,34);
    f(A,42,16,58,13,78,16,78,32,56,30,31,32);
    f(A,80,16,99,13,111,15,124,33,102,30,80,32);
    l(W,32,32,54,30,78,32,101,30,123,33);
    l(W,42,16,58,13,77,16);l(W,80,16,98,13,112,15);
    for(let i=0;i<5;i++){
      let y=17+i*3;
      l(C,44-i*2,y+1,56,y-1,73,y+1);l(C,84,y+1,98,y-1,111+i*2,y+1);
      b(A,53,y,56,y);b(A,91,y+1,96,y+1);
    }
    b(C,78,16,79,34);l(B,48,15,40,31);l(B,101,15,105,31);
    if(ledger){
      b(C,12,22,30,24);b(K,12,24,30,28);b(B,10,25,32,25);
      o(K,21,16,8,9);o(B,21,15,6,7);o(A,21,16,4,6);o(W,20,17,2,4);
      b(K,15,7,27,10);b(B,18,5,24,7);b(A,17,8,25,8);
      for(let u of [14,26])b(K,u,12,u,22);
      for(let x of [132,141,149,126]) {
        const n=1+rng(6);
        for(let j=0;j<n;j++){
          const y=33-(x%5)-2*j;
          o(K,x,y,6,2);o(C,x,y,5,1);b(A,x-4,y,x,y);d(W,x-3,y);
        }
        o(B,x,33-(x%5)-2*n,5,1);b(A,x-3,32-(x%5)-2*n,x+1,32-(x%5)-2*n);
      }
    }else{
      o(K,35,30,13,4);b(C,31,21,39,30);o(B,35,22,6,2);o(K,35,22,5,1);d(Y,39,24);
      o(K,104,28,9,8);o(R,104,28,8,7);o(F,104,27,6);o(C,104,28,5);
      l(F,100,26,104,31,108,26,104,29,100,26);d(H,103,23);
      lock(7,100,24,108,30);
    }
    // A nib and barred plume.
    const q=ledger?83:96;
    f(K,q,26,q+12,8,q+29,1,q+23,12,q+15,15);
    f(S,q+3,22,q+12,9,q+27,2,q+20,12,q+12,14);
    l(Q,q+1,25,q+14,12,q+27,2);
    for(let i=0;i<5;i++){
      l(Z,q+10+i*3,14-i*2,q+11+i*3,10-i*2);
      d(K,q+14+i*2,15-i);
    }
    l(W,q+1,25,q+3,22);d(K,q,26);
    if(ledger) cel(1,()=>{b(G,19,14,22,17);b(W,19,13,20,15);d(W,24,19)});
    else cel(1,()=>{b(F,100,26,102,27);d(H,105,25);d(F,104,23)});
    cel(2,()=>{d(Y,48,6);d(W,42,4);d(G,113,20);d(W,78,13)});
    break;
  }
  case 'lab': {
    stone();column(42);column(134);
    for(let x of [3,27,52,82,103,137]){
      b(K,x,11,x+15,12);b(B,x,12,x+15,12);
      for(let j=x;j<=x+11;j+=5){
        b(K,j,4,j+4,10);b(P,j+1,6,j+3,9);b(L,j+1,3,j+3,4);d(B,j+1,7);
      }
    }
    // A Worm condenser, two suspended flasks and a glass still.
    l(K,6,34,6,12,16,6,29,6,48,18,61,18,69,8,102,8,110,18,110,25);
    l(A,4,33,4,12,15,5,29,5,48,17,61,17,68,7,103,7,111,17,111,25);
    for(let x=10;x<47;x+=5) {
      l(C,x,27,x-2,17,x,12,x+2,13,x+3,24,x+5,26);d(B,x-1,14);
    }
    for(let [x,y,r,c] of [[77,23,13,true],[113,26,9,false],[51,29,7,false],[141,26,7,true]]){
      o(K,x,y,r+1);o(c?D:R,x,y,r);
      b(K,x-3,y-r-7,x+3,y-r+2);b(c?D:R,x-2,y-r-7,x+2,y-r+4);
      b(c?H:Y,x-3,y-r-7,x+3,y-r-7);b(c?T:F,x-1,y-r-6,x-1,y-r+5);
      o(c?T:F,x,y+3,r-2,r-4);
      b(c?D:R,x-r+2,y-3,x+r-2,y);
      b(c?J:H,x-r+3,y,x+r-3,y);
      l(c?J:H,x-r+1,y,x-r+2,y-4,x-3,y-r+2);
      d(c?J:H,x-r+3,y+4);d(c?J:H,x+r-4,y+3);
      o(c?D:R,x+1,y+4,2);d(c?J:H,x+2,y+4);
      lock(c?6:7,x-r+3,y-4,x+r-3,y+5);
    }
    b(C,0,37,159,38);b(K,0,39,159,39);
    wheel(23,29,10);b(K,134,34,155,37);b(A,132,34,155,34);
    cel(1,()=>{o(D,72,26,1);d(J,73,25);b(T,79,28,81,29);d(J,77,20)});
    cel(2,()=>{o(R,110,29,1);d(H,111,28);b(F,113,31,114,32);d(H,111,24)});
    cel(4,()=>{d(T,141,22);d(J,144,30);d(J,137,32)});
    break;
  }
  case 'crown':
  case 'chapel': {
    const sacred=motif==='chapel';
    stone();
    for(let x=10;x<=150;x+=23){
      o(K,x,13,10,17);o(P,x,13,8,15);o(K,x,13,7,14);
      o(sacred?D:C,x,12,6,12);
      for(let j=0;j<5;j++){
        l(K,x-6,2+j*6,x+6,12+j*6);l(K,x+6,2+j*6,x-6,12+j*6);
        d(sacred?T:A,x-3,8+j*4);
      }
      b(K,x-1,0,x,24);column(x+11);
    }
    b(K,0,28,159,39);
    for(let y=0;y<4;y++){b(P,46-y*9,30+y*3,114+y*9,30+y*3);b(V,42-y*9,31+y*3,118+y*9,31+y*3)}
    if(!sacred) {
      for(let i=0;i<7;i++)b(C,72-i*2,28+2*i,88+i*2,29+2*i);
      f(K,55,27,50,7,67,16,80,2,93,16,110,7,105,27);
      l(A,54,26,50,7,67,16,80,2,93,16,110,7,106,26);
      l(B,59,23,56,14,69,20,80,8,91,20,104,14,101,23);
      o(A,80,18,5);o(C,80,18,4);o(F,80,18,2);d(W,80,17);
      b(B,54,23,106,27);b(A,54,24,106,24);b(C,55,26,104,26);
      for(let x=59;x<104;x+=7)d(W,x,25);
      for(let [x,y] of [[50,7],[80,3],[110,7]]){o(K,x,y,3);o(A,x,y,2);d(W,x-1,y-1)}
    }else {
      o(K,80,14,17);o(D,80,14,15);o(T,80,14,14);o(K,80,14,13);
      for(let x of [65,71,88,95])b(R,x,6,x+1,36);
      for(let i=-2;i<=2;i++){
        let x=80+i*4;
        l(T,x-3,18,x,6,x+3,18,x,26,x-3,18);
      }
      o(K,80,14,7,4);o(J,80,14,6,2);o(K,80,14,2,3);
      b(K,56,29,103,35);b(D,56,29,103,30);b(T,62,29,95,29);
    }
    for(let x of [12,42,117,149]){
      b(B,x-1,24,x+1,34);b(K,x-3,34,x+3,36);
      o(C,x,23,5,2);b(A,x-5,22,x+5,22);flame(x,21,sacred);
    }
    cel(1,()=>{d(K,14,11);d(A,11,11);d(W,11,16);b(B,40,12,42,13);d(W,41,18)});
    cel(2,()=>{d(K,119,11);d(G,115,12);d(W,117,16);d(A,149,10);d(W,150,15)});
    cel(4,()=>{b(sacred?K:A,75,14,85,15);d(G,80,4)});
    break;
  }
  case 'cave':
  case 'peak':
  case 'shore': {
    const cave=motif==='cave',peak=motif==='peak';
    if(peak) stars();else if(cave) stone();else sunset(55);
    for(let i=-5;i<173;i+=13){
      const y=11+rng(17);
      f(K,i-11,36,i,y,i+12,36);l(S,i-6,y+10,i,y,i+4,y+6);d(Y,i,y);
    }
    if(cave){
      for(let i=0;i<167;i+=8){
        const y=4+rng(15);
        f(K,i-12,0,i,y,i+7,0);l(U,i-8,0,i,y-2,i+5,0);d(Y,i,y-2);
      }
      for(let x=6;x<151;x+=42){
        b(K,x,8,x+6,35);b(C,x+1,8,x+3,33);l(B,x+1,12,x+1,29);
        l(K,x+6,23,x+15,10);l(K,x-8,11,x,21);l(C,x+6,21,x+14,10);
        b(K,x-9,6,x+19,10);b(B,x-10,8,x+21,8);
        b(K,x+5,18,x+10,25);b(G,x+7,19,x+8,22);d(W,x+7,19);
      }
      belt();l(N,0,35,159,35);
    } else if(peak) {
      f(K,31,35,61,15,70,13,82,0,93,13,103,15,134,35);
      f(S,39,31,61,16,70,14,82,2,76,15,57,27,54,23);
      l(Y,45,26,61,16,70,14,82,1,91,12);l(U,54,24,67,16,62,26,70,19,83,5);
      l(S,95,16,102,16,119,28,109,25,100,26,92,17);
      l(D,74,22,78,13,84,6,90,20,114,35);
      l(T,69,32,80,22,81,12,85,7,86,14,99,28,113,36);
      l(J,82,14,85,18,78,29,81,32,75,39);
      for(let i=0;i<32;i++)d(T,74+rng(17),12+rng(25));
    }else{
      b(U,15,27,142,39);
      for(let i=0;i<120;i++){
        const x=rng(145)+7,y=28+rng(12);
        b((x>44&&x<66)?A:[P,N,S][rng(3)],x,y,x+rng(5),y);
      }
      for(let x=0;x<166;x+=6)if(x<40||x>=109)pine(x,36,10+rng(19));
      f(K,88,39,103,24,110,29,159,36,159,39);
      l(B,96,31,103,24,110,29);b(G,100,33,103,35);d(W,100,33);
    }
    if(cave||peak){
      for(let i=0;i<10;i++){
        const x=64+rng(31),y=29+rng(10);
        l(D,x,y,x+3,y-5,x+2,y-10);l(T,x+1,y,x+4,y-5);d(J,x+3,y-4);
      }
      cel(1,()=>{l(J,74,30,79,27,82,28);d(T,74,22);d(J,86,21)});
      cel(2,()=>{d(T,90,29);d(J,95,34);d(J,94,16);d(T,92,24)});
    }else skyFlecks();
    break;
  }
  case 'exchange':
  case 'dock': {
    const market=motif==='exchange';
    sunset(market?29:102);skyline();
    if(market){
      row(4,36,35,21);row(119,36,35,19);row(41,31,75,18,true);
      o(K,80,18,24,17);o(Z,80,18,22,16);o(N,80,18,21,14);
      for(let i=-3;i<=3;i++){
        let x=80+i*6;
        l(K,x,18,80+i*5,10,80+i*3,5,80,3);
        l(Q,x-1,18,79+i*5,10,79+i*3,5);
      }
      for(let y of [10,15])b(K,60,y,99,y);
      b(K,53,17,106,35);
      for(let i=56;i<104;i+=6){b(B,i,17,i+1,32);b(A,i+2,20,i+4,24);d(W,i+2,20)}
      for(let x=0;x<160;x+=26){
        f(K,x-1,32,x+3,24,x+21,24,x+25,32);
        for(let j=0;j<5;j++){
          const k=x+3+4*j;
          l(j%2?B:G,k,25,k-2,30,k,30,k+2,25);b(j%2?B:G,k-2,30,k+2,31);
        }
        b(K,x+1,32,x+23,39);b(C,x+3,36,x+21,38);b(A,x+4,36,x+11,36);
      }
    }else{
      b(D,0,32,159,39);
      for(let i=0;i<50;i++){const x=rng(156),y=32+rng(7);b(i%4?Z:H,x,y,x+rng(6),y)}
      for(let x of [21,109]){
        b(K,x,6,x+4,32);b(B,x+1,9,x+1,30);b(K,x-7,5,x+38,8);
        l(K,x,6,x+24,1,x+36,7,x+40,7);l(C,x+3,21,x+17,8);
        l(K,x+3,23,x+19,8);l(K,x+31,7,x+31,22,x+34,22,x+34,20);
        for(let q=0;q<33;q+=4)d(B,x+q,6);
      }
      f(K,48,27,109,27,102,35,54,35);b(B,51,29,106,29);row(63,28,24,7);stack(80,24,13);
      for(let x=57;x<103;x+=4)d(A,x,31);
    }
    skyFlecks();
    break;
  }
  // Post road to Saint Orra. The lamps of the toll house and the
  // coach are the same green. The driver's seat is conspicuously empty.
  case 'road': {
    sunset(99);
    // A long sawtooth escarpment behind the chimneys.
    f(6,0,5,30,9,49,6,62,11,74,13,86,16,98,18,124,11,139,17,159,12,159,35,0,35);
    for(let x=0;x<160;x++){
      const y=14+Math.round(3*Math.sin(x*.18)+6*Math.sin(x*.028-.7));
      b(5,x,y+rng(3),x,31);
      if(rng(3)===1) b(6,x,y+5,x,y+6+rng(5));
    }
    for(let x=108;x<154;x+=3){
      const y=12+rng(9);
      b(V,x,y,x+4,25);l(V,x-1,y,x+1,y-3,x+4,y);
      for(let j=y+1;j<22;j+=3)d(rng(3)?6:7,x+1+rng(3),j);
    }
    for(const [x,y] of [[118,7],[128,5],[134,10],[142,6]]){
      b(V,x,y+3,x+3,19);b(5,x-1,y+3,x+4,y+4);
      f(V,x-1,y+3,x+1,y-3,x+3,y+3);d(7,x+1,y+6);
      d(6,x+1,y+7);d(6,x+1,y+8);
    }
    b(P,0,22,159,32);
    for(let i=0;i<94;i++){
      const x=rng(160),y=22+rng(10);b(i%3?L:C,x,y,x+rng(6),y);
    }
    for(let x=0;x<160;x+=13){
      b(K,x,23,x+4,31);b(B,x+1,23,x+1,29);
      b(V,x-1,20,x+5,22);b(L,x,20,x+4,20);
      l(K,x+3,24,x+9,26,x+13,24);
    }
    b(V,0,31,159,39);b(L,0,29,159,31);b(K,0,36,159,39);
    for(let i=0;i<120;i++){
      const x=rng(160),y=29+rng(10);b([P,C,K,B,L][rng(5)],x,y,x+rng(8),y);
    }
    // Clumps of wild fennel, stone piers and a gas lamp on the verge.
    for(const [x,r] of [[-4,4],[4,3],[12,5],[24,3],[139,2],[145,4],[156,5]]){
      f(K,x-2*r,32,x,27-6*r,x+2*r,32);
      for(let y=23-4*r;y<=31;y+=2) {
        const w=Math.max(1,Math.floor((y-22+5*r)*.40));
        l(K,x-w-1,y+2,x,y-4,x+w,y);d(V,x+w-1,y-2);
      }
    }
    function post(x){
      b(K,x-2,17,x+1,33);b(K,x-3,28,x+2,35);b(V,x-1,15,x-1,31);
      b(K,x-4,16,x+3,18);f(K,x-2,16,x-4,8,x+3,8,x+1,16);
      f(K,x-5,8,x,3,x+4,8);l(K,x,2,x,6);
      b(Z,x-2,9,x+1,14);b(N,x-1,10,x,14);b(Q,x-1,10,x-1,12);
      d(Q,x,11);d(N,x+2,17);d(N,x-4,17);
    }
    post(35);
    lock(6,32,8,39,15);
    // Across the wet causeway, the level pink band picks out all four legs.
    b(6,87,20,119,28);b(7,87,21,118,22);b(5,87,27,119,28);
    for(let j=0;j<22;j++){
      const x=87+rng(30),y=23+rng(7);
      b(j%3 ? 5 : 7,x,y,x+rng(5),y);
    }
    b(L,85,29,123,29);b(P,86,31,121,31);
    b(V,85,19,91,31);b(C,87,22,87,31);b(V,84,19,91,20);
    f(6,100,13,109,10,113,8,115,6,117,9,116,12,123,12,123,15,129,17,132,18,132,20,122,19,118,22,105,21);
    b(7,101,12,108,14);b(7,107,10,110,13);b(7,111,8,114,13);
    b(7,112,12,120,17);b(6,114,11,117,13);b(6,119,16,121,17);
    b(7,105,14,114,18);b(5,104,19,111,19);
    lock(1,104,8,119,15);
    lock(1,88,16,119,23);
    // Thin snags and half-buried markers at both ends of the road.
    l(V,15,28,12,18,17,10,17,2);l(V,16,15,20,12,23,6,26,5);
    l(K,17,7,13,4,13,2);l(K,134,27,140,19,141,12,138,8,138,4);
    l(K,140,16,143,12,143,9,147,6);
    for(const x of [12,136,152]){
      b(K,x-2,27,x+1,35);b(C,x,28,x,32);d(B,x,28);
    }
    // The mail coach, its high luggage rack and pair of steel wheels.
    o(K,77,33,39,1);
    b(K,51,11,76,25);b(V,52,13,74,23);b(K,49,11,78,12);
    b(C,51,10,75,10);b(B,54,10,71,10);b(K,54,7,71,9);
    b(P,56,7,60,8);b(C,63,6,70,8);d(B,70,6);b(K,67,6,67,8);
    b(K,53,6,53,11);b(K,72,6,72,11);
    for(let x=53;x<=71;x+=6){
      b(K,x,13,x+5,20);b(C,x+1,14,x+4,19);
      b(B,x+1,14,x+3,17);b(G,x+1,14,x+2,16);
      if(x===59){d(K,x+3,16);b(V,x+2,17,x+3,19);}
    }
    b(C,54,12,73,12);b(B,57,12,64,12);b(B,73,12,73,22);
    b(K,49,24,83,26);b(B,52,22,73,22);d(G,63,23);b(K,77,19,85,21);
    b(K,78,16,78,23);l(K,77,21,81,25,84,25);b(G,77,14,78,15);
    l(K,81,22,92,24,104,22);l(K,84,18,96,19,112,15);
    for(const [x,r] of [[55,6],[75,5]]){
      o(K,x,28,r+1);o(B,x,28,r);o(V,x,28,r-1);
      l(C,x-r,28,x+r,28);l(C,x,28-r,x,28+r);
      for(let n of [-1,1])l(K,x-3,28+n*3,x+3,28-n*3);
      o(K,x,28,2);o(G,x,28,1);d(B,x+1,28);
    }
    // A high-stepping post horse. The near traces and the off legs
    // have separate highlights, so the gait still reads at 1x.
    l(V,96,23,100,28,96,31,97,32);l(V,107,23,110,27,109,32,111,32);
    f(K,92,22,95,18,103,19,107,17,109,12,112,10,115,12,
      118,16,116,18,112,16,111,22,107,25,97,25,94,23);
    l(K,113,12,113,8,115,11);l(K,109,13,108,11,109,10);
    l(K,97,23,94,27,90,31,92,32);l(K,106,23,113,26,116,30,115,31);
    l(K,96,19,93,18,89,22,86,22);l(V,94,20,91,23,87,24);
    l(B,95,19,98,19,100,20);l(C,105,19,110,12,112,11,114,12);
    l(V,108,19,107,22,104,23,100,23);l(B,103,19,104,24);d(W,114,13);d(B,116,16);
    l(G,94,21,104,22);l(V,108,24,113,26);d(C,91,31);
    for(let i=0;i<60;i++){
      const x=rng(160),y=36+rng(4);
      l(K,x,y,x-1-rng(3),y-rng(x<38||x>135?10:3));d(P,x,y);
    }
    cel(1,()=>{d(Q,35,11);d(N,33,13);d(Z,36,12);d(7,125,16);d(W,77,14)});
    cel(2,()=>{d(7,132,15);d(6,116,20);b(L,81,32,83,32);d(B,94,30)});
    break;
  }
  default: throw Error(String(motif));
  }
  return a.finish();
}
