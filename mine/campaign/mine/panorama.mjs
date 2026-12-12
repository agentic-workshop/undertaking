import {sheet,rand} from './press.mjs';
import {split} from './yard.mjs';

// A separately engraved 480 by 120 elevation. At the surface the lens
// is only a third as wide as this drawing. Work from back to front.
// Pillars, rooflines and cargo sockets share the 1x survey coordinates.
export function panorama(stage,wind=0){
  const a=sheet(480,120);
  const {dot:d,rect:b,line:l,poly:f,oval:o,lock,hatch:h}=a;
  const rng=rand(8127);
  const K=25,S=26,A=27,H=24,V=9,U=10,M=11,Z=17,N=18,Q=19,D=13,B=14,G=15,R=21,J=22,F=23;
  b(H,0,0,479,119);
  // The cinder clouds get a little parallax, below the path of the sun.
  for(let [x,y,w] of [[-3,11,26],[29,16,24],[70,8,31],[94,12,18],[125,30,17],[137,22,35],
                      [165,18,16],[188,28,17],[208,13,21],[242,8,19],[272,26,21],[288,5,27],
                      [326,12,30],[342,17,10],[367,21,18],[412,11,48],[445,17,14],[461,23,19]]){
    // A high cloud retains its place in the moving sun band.
    b(S,x,y,x+w,y);b(S,x+3,y-1,x+w-5,y-1);
    b(S,x+7,y-2,x+(w>>1)+2,y-2);b(H,x+10,y,x+w-8,y);
    b(A,x+5,y+1,x+9,y+1);d(A,x+2,y+1);d(S,x+w+3,y);
  }
  // Furthest west is a range of basalt. Faceted snow falls away in a
  // ragged strip of afterglow. No repeated sawtooth skyline.
  const summits=[[0,30,59],[34,47,33],[58,37,36],[108,22,55],[136,41,39],
    [165,31,40],[187,44,33],[218,37,50],[241,53,29],[290,40,44],
    [314,27,58],[331,39,30],[354,45,25],[381,34,54],[427,36,50],[472,21,51]];
  for(let [x,y,w] of summits) {
    const q=Math.floor(w/4);
    f(S,x-w,85,x-q*2,y+q+6,x-7,y+9,x-3,y+3,x,y,x+5,y+4,x+8,y+10,
      x+q+3,y+11,x+q*2+2,y+q+6,x+w,86);
    f(K,x-w+5,84,x-q*2+1,y+q+8,x-8,y+13,x-1,y+2,x-6,y+17,
      x-q,y+20,x-12,y+26,x-24,y+30,x-29,y+40);
    l(A,x-12,y+12,x-9,y+12,x-6,y+9,x-4,y+5,x-2,y+2,x,y,x+5,y+4,x+8,y+10);
    f(H,x-6,y+10,x,y+1,x+6,y+9,x+3,y+8,x+3,y+13,x+1,y+10,x-1,y+6,x-5,y+13);
    l(A,x-3,y+6,x-1,y+2,x,y+1,x+1,y+6,x+3,y+8);d(H,x-5,y+16);
    l(H,x+1,y+3,x+5,y+11,x+8,y+15,x+10,y+15,x+15,y+23);
    l(K,x+4,y+12,x+6,y+18,x+9,y+20,x+10,y+25,x+24,y+37);
    l(K,x+4,y+16,x+1,y+22,x-5,y+26,x-9,y+35);
    l(H,x+10,y+12,x+13,y+14,x+16,y+14,x+21,y+20);
    for(let i=0;i<34;i++){
      const dx=rng(26)-13,k=y+13+Math.abs(dx)+rng(9);
      l(i%4?S:K,x+dx,k,x+dx+(i%2?2:-1),k+2);
      if(i%7===0) d(H,x+dx,k-3);
    }
  }
  // Slide the rock face behind the ironwork by half a tile. Keep the
  // moving relief inside the two hardware rows reserved for this pass.
  if(wind) {
    for(let j=63;j>=48;j--) for(let i=0;i<480;i++) {
      if((i%64)>=8 && (i%64)<48) d(a.ink[(j-Math.min(2,wind)*3)*480+i],i,j);
    }
  }
  // Dim towers and waste heaps behind the main works. Windows are a
  // single warm pixel against the first dark.
  for(let x=-9;x<489;x+=5){
    const y=61+rng(13),w=5+rng(7);
    b(K,x,y,x+w,98);b(S,x,y+1,x+w-1,y+1);
    if(rng(2))f(K,x-1,y,x+(w>>1),y-6,x+w+1,y);
    if(rng(5)===0)b(K,x+2,y-11,x+4,y);
    for(let i=1;i<w-1;i+=3)for(let j=y+4;j<92;j+=4)d(rng(7)?S:A,x+i,j);
  }
  b(V,0,93,479,111);
  for(let i=0;i<190;i++){
    const x=rng(480),y=94+rng(15);
    b([S,Z,D,U][i%4],x,y,x+rng(10),y);
  }
  b(8,0,98,479,99);b(D,0,98,479,98);
  for(let x=1;x<480;x+=9){b(K,x,95,x+1,106);d(B,x,95)}
  function poplar(x,y,size){
    o(K,x,y-size,4,size);b(K,x-1,y-8,x,y);
    for(let j=-size;j<size;j+=2){
      const k=y-size+j;
      b(K,x-4+rng(3),k,x+3+rng(2),k);d(U,x-3,k);d(S,x-2,k-1);
    }
    l(V,x+1,y-4,x,y-24);d(N,x,y-25);
  }
  for(let x=0;x<486;x+=15)poplar(x,97,8+rng(12));
  function chimney(x,y,base,width=6) {
    const j=width;
    f(K,x-j-2,base,x-j,y,x+j,y,x+j+2,base);
    b(D,x-j+1,y+3,x+j-2,base);
    b(B,x-j+1,y+2,x-j+2,base);
    for(let v=y+4;v<base;v+=3) {
      for(let i=x-j;i<x+j-1;i+=5)d(K,i+((v&1)?1:2),v);
      if((v-y)%12===1){b(K,x-j,v,x+j,v+1);b(B,x-j+2,v,x+j-3,v)}
    }
    b(K,x-j-2,y-2,x+j+2,y+1);b(B,x-j-2,y-2,x+j,y-2);b(S,x-j,y+1,x+j-1,y+1);
    b(K,x+j+2,y+3,x+j+3,base);
    for(let v=y+6;v<base;v+=4)b(S,x+j,v,x+j+2,v);
  }
  function mansard(x,y,w,height,red){
    const top=y-height;
    b(K,x-2,top,x+w+2,y);b(red?D:Z,x,top+2,x+w-2,y-1);
    b(V,x+w-6,top+2,x+w,y-2);b(S,x,top+2,x+1,y-2);
    for(let j=top+4;j<y;j+=3){
      for(let k=x+((j&1)?2:6);k<x+w-4;k+=7)d(K,k,j);
    }
    f(K,x-3,top,x+4,top-15,x+w-6,top-15,x+w+2,top);
    f(V,x-1,top-1,x+6,top-13,x+w-7,top-13,x+w-1,top-1);
    b(U,x+5,top-13,x+w-7,top-12);
    l(S,x,top-3,x+6,top-15,x+w-6,top-15,x+w,top-3);
    for(let j=top-11;j<=top-2;j+=2)
      for(let i=x+5;i<x+w-5;i+=4){b(U,i+(j%3),j,i+1+(j%3),j);d(K,i+2,j+1)}
    for(let i=x+8;i<x+w-5;i+=12) {
      f(K,i-4,top-6,i,top-11,i+4,top-6);b(K,i-3,top-6,i+3,top-1);
      l(M,i-4,top-6,i,top-11,i+4,top-6);
      b(N,i-1,top-6,i+1,top-3);b(K,i,top-5,i,top-2);d(Q,i-1,top-5);
    }
    b(K,x-3,top-1,x+w+2,top+3);b(red?B:N,x-2,top,x+w,top);
    for(let k=x;k<x+w;k+=4)d(red?G:Q,k,top+2);
    for(let i=x+5;i<x+w-7;i+=11){
      for(let j=top+8;j<y-4;j+=13) {
        o(K,i+1,j,4,3);b(K,i-3,j,i+5,j+6);
        b(B,i-2,j-1,i+3,j+5);b(G,i-1,j-2,i+2,j+4);
        b(K,i,j-2,i,j+5);b(K,i-2,j+1,i+3,j+1);
        b(D,i-3,j+6,i+4,j+6);d(G,i-2,j+6);d(K,i+3,j+5);
      }
    }
    b(K,x-1,y-3,x+w+1,y);b(B,x,y-3,x+w-3,y-3);
    b(V,x-1,top-18,x+3,top-4);b(K,x,top-17,x+4,top-6);
    b(B,x+1,top-16,x+1,top-9);d(A,x+2,top-18);
  }
  if(stage>0) {
    chimney(51,35,99);mansard(8,103,57,32,0);
    mansard(350,98,53,18,1);chimney(411,33,88);
  }
  if(stage===2){
    chimney(95,18,82);chimney(319,20,87);chimney(386,29,92);
    mansard(4,107,72,52,1);mansard(402,100,66,38,0);
    o(K,48,51,16);o(B,48,51,14);o(K,48,51,13);o(G,48,51,11);
    for(let i=0;i<12;i++)d(K,48+Math.round(9*Math.sin(i*Math.PI/6)),51+Math.round(9*Math.cos(i*Math.PI/6)));
    l(K,48,44,48,51,54,53);
  }
  mansard(65,109,66,stage?39:26,1);
  mansard(134,109,41,28,0);mansard(403,110,63,stage?30:21,1);
  chimney(204,stage?38:57,101);
  b(K,0,109,479,119);b(U,0,110,479,115);
  for(let x=0;x<480;x+=8){b(V,x,112,x+6,114);d(M,x+1,112)}
  // Winding headgear centred over x=10. Both feet have three separate
  // I-beams, diagonal ties, a catwalk and a tiny service ladder.
  const x0=252;
  for(let side of [-1,1]){
    const x=j=>x0+side*j;
    for(let j=0;j<11;j++)
      l(j===1?N:j===4?S:K,x(7+j),29,x(33+j),110);
    for(let j=0;j<6;j++){
      const n=j*4+12,y=39+j*12;
      l(K,x(n-1),y,x(n+10),y);l(B,x(n-1),y+1,x(n+9),y+1);
      l(Z,x(n),y+2,x(n+12),y+10);l(B,x(n+1),y+2,x(n+13),y+10);
      l(U,x(n+7),y+1,x(n+4),y+11);d(A,x(n+1),y);
    }
    for(let j=0;j<3;j++){
      const y=48+21*j,w=22+7*j;
      b(K,x0-w,y,x0+w,y+4);b(N,x0-w+2,y+1,x0+w-2,y+1);
      b(D,x0-w+1,y+3,x0+w-1,y+3);
      for(let i=x0-w+2;i<x0+w;i+=6)d(G,i,y+1);
      l(K,x(w-5),y+3,x(2),y+23);l(B,x(w-6),y+3,x(2),y+22);
      l(V,x(w),y+4,x(2),y+24);
      l(K,x(4),y+4,x(w-3),y+23);
    }
    b(K,Math.min(x(29),x(43)),104,Math.max(x(29),x(43)),114);
    l(U,x(32),106,x(41),106);
    b(K,x(8),38,x(8),101);b(N,x(7),39,x(7),96);
  }
  // Two runs of cable catch the sun, then disappear inside the cage.
  for(let y of [12,42]){
    l(K,149,y+58,248,y,253,y+2);
    l(B,149,y+57,248,y-1,252,y);l(K,149,y+59,247,y+1,250,y);
  }
  for(let x of [249,255]){b(K,x,25,x+1,98);b(B,x,54,x,89)}
  for(let j=0;j<3;j++){
    const x=221+j;
    l(K,x,42,x-20,98);l(K,x+7,42,x-13,98);
  }
  for(let j=0;j<12;j++){let x=221-2*j,y=42+5*j;b(S,x,y,x+6,y);d(A,x,y)}
  const wx=252,wy=30;
  o(K,wx,wy,20);o(B,wx,wy,18);o(K,wx,wy,17);o(N,wx,wy,16);o(K,wx,wy,15);
  for(let j=0;j<16;j++) {
    const dx=Math.round(Math.sin(Math.PI*j/8)*15),dy=Math.round(Math.cos(Math.PI*j/8)*15);
    l(j&1?U:S,wx,wy,wx+dx,wy+dy);d(A,wx+dx,wy+dy);
  }
  l(A,234,30,235,24,239,18,245,14,251,12);
  o(B,wx,wy,6);o(K,wx,wy,5);o(G,wx,wy,3);o(D,wx,wy,2);d(A,wx-1,wy-1);
  // A single overhead crane terminates over the freight hook, x=15.
  b(K,280,46,292,113);b(N,282,46,284,107);b(Z,285,46,289,106);
  for(let y=52;y<101;y+=9){
    l(S,284,y,290,y+6,284,y+9);d(B,283,y+1);d(M,289,y+5);
  }
  l(K,280,43,307,28,373,43);l(B,280,44,307,29,373,44);
  b(K,278,44,382,55);b(B,278,45,380,45);b(N,278,53,380,53);
  for(let x=280;x<378;x+=9){
    l(S,x,51,x+4,47,x+8,51);d(A,x,52);d(M,x+4,46);
  }
  for(let i=0;i<5;i++)l(i===2?S:K,287,97-i,329,53-i);
  o(K,286,51,7);o(N,286,51,5);o(K,286,51,3);d(A,286,50);
  l(N,290,94,327,54);l(Q,288,82,289,78);
  for (let k=0;k<=2;k++) {
    const w=22+k*7,y=48+21*k;
    b(B,x0-w+2,y,x0+w-2,y);
    for(let j=x0-w+4;j<x0+w;j+=7)d(G,j,y);
  }
  b(K,290,79,304,97);b(D,292,80,303,94);b(B,292,81,303,83);
  b(K,293,85,302,91);b(A,294,86,295,89);b(A,299,86,301,89);
  o(K,372,48,6);o(B,372,48,4);o(K,372,48,3);d(A,372,47);
  for(let x of [369,374]) {
    l(K,x,51,x+1,76);l(N,x+1,51,x+2,76);
  }
  b(K,369,73,376,78);b(B,369,75,375,76);
  l(K,373,77,373,81,377,84,376,88,371,90,367,88,367,85);
  l(N,372,77,372,82,376,85,375,87,371,89,368,88);
  for(let x of [57,171,219,300,411,470]){
    b(K,x-1,90,x+1,110);b(B,x-1,93,x-1,109);
    b(K,x-2,84,x+2,90);b(A,x-1,85,x+1,88);d(A,x+1,107);
    b(B,x-3,89,x+3,89);d(H,x,86);
  }
  b(K,0,111,479,115);b(B,0,111,479,111);b(D,0,113,479,113);
  for(let x=0;x<480;x+=8) {
    b(U,x,116,x+5,117);d(B,x+1,116);d(K,x+2,117);d(M,x,112);
  }
  // Preserve a few entire pen families for the machine accents.
  lock(3,87,90,120,105);lock(3,408,94,453,105);
  for(let x=240;x<266;x+=8)lock(3,x,28);
  lock(4,280,49,282,103);
  lock(3,366,45,374,51);
  lock(4,370,55,375,89);
  for(let dx of [-1,1]){
    l(B,wx+dx*18,43,wx+dx*39,108);l(N,wx+dx*13,45,wx+dx*34,109);
    l(G,wx+dx*13,46,wx+dx*15,52);
    for(let i=0;i<6;i++)d(A,wx+dx*(19+3*i),49+i*10);
  }
  o(K,wx,wy,4);o(G,wx,wy,3);o(D,wx,wy,2);d(A,wx-1,wy-1);
  for(let i=0;i<16;i++){
    const dx=Math.round(Math.sin(Math.PI*i/8)*15),dy=Math.round(Math.cos(Math.PI*i/8)*15);
    l(i%2?B:S,wx+Math.round(dx/4),wy+Math.round(dy/4),wx+dx,wy+dy);
  }
  if(stage===2)lock(3,41,42,55,58);
  return split(a);
}
