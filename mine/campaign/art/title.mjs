// Plate for the campaign title. Hand-set serif capitals, 1px ink outlines
// and a 160-pixel panorama. Each of the three moving layers uses a few tiles.
import {page,random} from './pens.mjs';
import {readFileSync} from 'node:fs';

export function cover(buildLabel){
  const a=page(18,[
    '110d20 302040 582c51 9a465c',
    '160f21 6d3254 c65b57 ff9871',
    '220e29 a74156 f87c57 ffda86',
    '120f21 3a2a48 654463 ae6666',
    '110d20 6b2c49 ce5c46 ffbc68',
    '100e1d 193449 008d81 6fffd4',
    '140d22 8d4051 f4ae65 ffedd0'
  ]);
  const {dot:d,box:b,plane:f,line:l,oval:o,hatch:h,lock,cel}=a;
  const rng=random(571149);
  const K=4,L=5,M=6,P=7,V=9,R=10,H=11,W=13,Y=14,A=15,J=17,B=18,C=19,D=21,E=22,F=23,Q=25,T=26,G=27;
  b(K,0,0,159,143);
  // Long, dirty strips of cloud and the last light behind Orra.
  b(L,0,0,159,48);b(M,0,10,159,30);b(P,0,21,159,34);
  b(R,0,33,159,57);b(Y,0,40,159,54);b(H,0,47,159,58);
  for(let i=0;i<160;i+=4) {
    const y=8-Math.round(1.5*Math.sin(i/15));
    d(M,i,y);d(M,i+1,y-1);if(y<8)d(M,i+2,y+3);
  }
  for(let i=0;i<44;i++){
    const x=rng(160),y=rng(28);
    d(i%6?P:H,x,y);if(i%11===0){d(P,x-1,y);d(P,x+1,y);d(H,x,y-1)}
  }
  for(const [x,y,w] of [[-6,17,32],[2,15,17],[27,20,10],[39,24,21],[48,23,8],[14,27,23],
        [57,29,14],[92,30,22],[114,24,17],[117,23,33],[135,15,28],[97,15,11],[23,33,34],[128,32,32]]) {
    l(y>24?R:P,x,y,x+w,y);l(y>24?H:R,x+2,y+1,x+(w>>1),y+1);
    d(y>22?R:P,x-2,y);d(H,x+w+3,y);
  }
  for(let n=0;n<50;n++){
    const dx=Math.sin(n*Math.PI/25),dy=Math.cos(n*Math.PI/25),len=20+(n%5===0?8:n%2?1:3);
    l(n%5?P:R,80+Math.round(dx*16),29+Math.round(dy*16),
      80+Math.round(dx*len),29+Math.round(dy*len));
  }
  o(Y,80,29,18);o(W,80,29,17);o(A,80,29,16);o(Y,80,29,15);
  o(K,80,27,14);o(W,80,28,13);o(K,80,30,12);
  for (let y=2;y<12;y+=3) d(A,80,y);
  l(W,74,27,80,24,86,27,80,30,74,27);l(H,75,27,80,25,85,27,79,29,75,27);
  o(Y,80,27,2,3);d(A,80,27);l(K,80,24,80,28);d(A,79,26);
  for(const [x,y,w] of [[-5,27,47],[26,35,30],[41,31,34],[59,37,21],[111,31,40],[121,26,31],[152,29,30]]){
    f(M,x-w,62,x-9,y+6,x-5,y+5,x,y,x+6,y+6,x+9,y+8,x+w,64);
    f(L,x-6,y+6,x,y+1,x+3,y+4,x+1,y+5,x+7,y+12,x+2,y+10,x+7,y+19);
    l(R,x-9,y+6,x-5,y+5,x,y,x+3,y+3);l(P,x-1,y+2,x-4,y+8,x-11,y+15);
  }
  f(K,24,66,48,52,53,51,62,43,65,43,72,36,76,34,80,30,84,36,87,37,
    95,45,101,47,110,55,123,60,132,68);
  f(J,36,63,56,51,66,44,75,36,80,31,76,44,74,43,68,52,61,55,54,61);
  l(C,44,55,52,51,56,49,62,43,65,43,72,36,75,35,80,30,84,36,87,37,95,45,101,47,106,51);
  l(B,56,53,65,46,67,46,74,38,72,42,70,43,67,49,62,54);
  l(D,70,46,76,37,78,36,79,32);l(E,72,37,75,35,80,30,82,34,83,34,86,40);
  f(M,82,35,91,43,90,45,106,54,86,48);l(P,91,44,99,47,108,55);
  l(V,83,40,87,46,89,46,94,51);l(J,79,40,75,48,69,54);
  // Spires of the wards. Tiny isolated dormers survive the native LCD.
  for(let i=0;i<33;i++){
    const x=i*5-3,y=48+rng(10),w=3+rng(6);
    b(L,x,y,x+w,66);f(J,x-1,y,x+2,y-4,x+w-2,y-4,x+w+1,y);
    l(P,x-1,y,x+2,y-4,x+w-2,y-4);
    if(i%3===1){l(L,x+1,y+1,x+1,y-9);d(R,x+1,y-10)}
    for(let j=y+1;j<66;j+=4)for(let k=x+1;k<x+w;k+=3)d(i%2?D:H,k,j);
  }
  // Western clock and domed railway hotel.
  b(K,0,45,34,67);b(J,0,48,32,58);b(K,2,46,32,48);
  for(let x=2;x<34;x+=4){
    b(D,x,50,x+1,53);d(F,x,50);b(B,x+2,49,x+2,56);
    b(K,x-1,55,x+2,55);d(C,x,55);b(E,x,58,x+1,64);b(F,x,59,x,63);
  }
  for(const x of [4,14,29]){
    b(K,x-4,33,x+4,49);b(J,x-3,32,x+3,46);
    f(K,x-5,34,x-2,30,x-1,24,x,22,x+1,25,x+2,29,x+5,34);
    l(B,x-4,33,x-1,28,x,22,x+1,27);d(F,x+2,31);
    b(D,x,36,x+1,38);d(F,x,36);l(C,x+4,35,x+4,43);
  }
  const t=19;
  b(K,t-7,28,t+7,64);b(J,t-5,33,t+5,58);
  o(K,t,29,7);o(B,t,28,6);o(L,t,28,5);
  f(K,12,30,17,22,t,10,21,22,26,30);
  l(P,13,29,17,22,t,10,20,21,24,29);
  l(K,t,17,t,6);l(F,17,8,21,8);d(F,t,6);
  b(C,t-7,30,t+7,30);b(K,t-6,32,t+6,34);
  o(D,t,39,5);o(K,t,39,4);o(F,t,39,3);l(K,t,36,t,39,t+2,40);
  b(B,t-7,45,t+7,45);
  for(let i of [-4,-1,2]){b(K,t+i,48,t+i+2,58);b(E,t+i,49,t+i+1,54);d(F,t+i,49)}
  for(let x=37;x<70;x+=7) {
    const y=52+rng(5);
    b(K,x,y,x+8,69);f(K,x-1,y,x+2,y-7,x+5,y-7,x+8,y);
    l(B,x-1,y,x+2,y-7,x+4,y-7);d(H,x+3,y-6);
    for(let i=x;i<x+7;i+=3){d(F,i,y+2);d(E,i,y+3);d(D,i,y+5)}
  }
  // Foundry smoke, flues and steel headframe.
  for(let [x,y] of [[152,19],[133,26],[110,37],[105,45]]){
    for(let k=0;k<16;k++){
      const dx=x+k*2,dy=y-2-Math.round(Math.sin(k*.45)*2)-k;
      o(L,dx,dy,3+(k>>2),2+Math.round(k/6));d(M,dx+1,dy+1);
    }
    b(K,x-2,y,x+2,64);b(B,x-1,y+2,x-1,49);b(K,x-3,y,x+3,y+1);d(F,x-2,y+1);
    b(J,x,y+4,x+1,51);b(K,x-2,y+7,x+1,y+8);
  }
  b(K,102,51,159,70);
  for(let x=94;x<=160;x+=12){
    const y=48+rng(6);
    f(K,x-3,y+2,x+5,y-5,x+12,y+2,x+11,68,x-2,69);
    l(C,x-3,y+2,x+5,y-5,x+9,y-1);
    for(let k=x;k<x+10;k+=3){b(E,k,y+3,k+1,y+6);d(F,k,y+3);d(D,k,y+9)}
  }
  for(const x of [118,129]){
    l(K,x,33,x,66);l(K,x-1,32,x-1,66);l(B,x+1,32,x+1,66);
  }
  for(let i=0;i<4;i++){
    l(K,118,33+8*i,129,41+8*i);l(K,118,41+8*i,129,33+8*i);
    b(K,116,32+8*i,131,33+8*i);b(D,116,32+8*i,127,32+8*i);
  }
  l(K,117,32,107,62,110,62,118,35);l(K,131,33,144,61,140,61,130,37);
  l(D,116,34,107,60);l(K,119,21,91,44);l(K,129,20,158,40);
  o(K,123,26,9);o(D,123,26,8);o(K,123,26,7);o(P,123,26,6);
  for(let n=0;n<8;n++){
    const v=n*Math.PI/4;
    l(K,123,26,123+Math.round(7*Math.cos(v)),26+Math.round(7*Math.sin(v)));
  }
  o(K,123,26,2);d(F,123,26);b(K,115,34,132,35);b(F,119,34,126,34);
  // Valley viaduct. The forbidden colour runs out of its central arch.
  b(K,0,64,159,143);
  b(K,58,58,100,66);b(C,58,58,101,58);b(D,57,60,99,60);
  for(let x=61;x<=97;x+=9) {o(J,x,65,3,4);b(J,x-3,65,x+3,67);b(K,x-3,67,x+3,68)}
  o(K,80,63,7);o(T,80,64,4);o(Q,80,64,3);l(G,80,64,80,61);d(G,79,65);
  l(T,78,67,79,65,78,62,80,56,79,54,82,50,81,46,80,41);d(G,81,52);d(G,79,59);
  lock(6,76,46,87,68);
  for(let k=0;k<64;k++){let x=rng(160),y=62+rng(7);d(k%4?L:D,x,y)}
  l(D,131,35,140,57);b(E,116,33,124,33);b(C,121,36,122,43);
  l(J,22,19,20,11);d(F,21,12);d(F,18,15);d(E,26,38);d(C,15,32);
  b(C,6,43,10,43);b(C,26,47,33,47);b(D,142,55,144,55);d(H,152,27);
  for(const x of [105,121,145,155]){d(F,x,63);d(E,x+1,62);d(C,x+2,64)}
  letter(a,buildLabel);
  cel(1,()=>{b(K,74,25,86,29);l(W,74,26,78,28,83,28,86,26);d(Y,80,29)});
  cel(2,()=>{d(F,6,52);b(F,28,59,29,61);d(H,56,53);d(F,112,55);b(E,150,56,151,57);d(H,119,25)});
  cel(4,()=>{l(G,80,50,79,54,81,58,79,63,82,66);d(G,83,52);d(T,80,46)});
  return a.finish();
}

function letter(a,buildLabel) {
  const {dot:d,box:b,line:l,lock}=a;
  // A condensed display face drawn for a single logotype. Individual
  // letters interlock, gathering into a long fine point on the initial U.
  const K=0,D=1,A=2,F=3;
  let x=7,y=73;
  const points=new Set();
  function draw(i,j,u,v,w=1){
    const length=Math.max(Math.abs(i-u),Math.abs(j-v),1);
    for(let k=0;k<=length;k++){
      const a=Math.round(i+(u-i)*k/length),b=Math.round(j+(v-j)*k/length);
      for(let t=0;t<w;++t)points.add(x+a+t+(y+b)*160);
    }
  }
  function stem(i,h=18,w=3,top=true,bottom=true){
    draw(i,0,i,h,w);
    if(top){draw(i-2,0,i+w+1,0);draw(i-1,1,i+w,1)}
    if(bottom){draw(i-1,h-1,i+w,h-1);draw(i-2,h,i+w+1,h)}
  }
  function arm(i,j,w=9){
    draw(i,j,i+w,j);draw(i,j,i+w,j+(j?-1:1));
    draw(i+w,j,i+w,j+(j?-4:4));
  }
  const N=()=>{stem(2,18,1);stem(10,18,1);draw(2,0,9,18,2);draw(2,0,8,16,3)};
  const widths={U:13,N:13,D:12,E:11,R:13,T:12,A:13,K:13,I:7,G:12};
  const set={
    U:()=>{stem(2,14,3,true,false);stem(10,14,1,true,false);
      draw(2,14,6,19,2);draw(4,14,7,18);draw(6,19,10,15);draw(6,19,6,21);
      draw(2,3,0,1);draw(0,2,0,5)},
    N,
    D:()=>{stem(2,18);draw(3,0,7,0);draw(5,1,8,1);draw(7,0,9,3,2);
      draw(9,4,9,14,3);draw(9,15,7,18,2);draw(8,17,5,17);draw(8,18,5,18)},
    E:()=>{stem(2,18);arm(3,0,7);arm(3,18,7);draw(2,9,8,9);draw(8,6,8,11);draw(7,8,7,10)},
    R:()=>{stem(2,18);draw(4,0,8,0);draw(5,1,9,1);draw(8,0,10,3,2);draw(9,3,9,6,3);
      draw(10,6,6,9,2);draw(3,9,8,9);draw(6,10,10,18,3);draw(10,18,13,18);draw(12,17,13,16)},
    T:()=>{stem(5);arm(1,0,10);draw(0,0,0,4);draw(1,0,1,2);draw(10,1,10,3)},
    A:()=>{draw(6,0,1,18);draw(6,1,2,17);draw(6,0,10,18,2);draw(6,2,9,18,2);draw(0,18,4,18);
      draw(8,18,12,18);draw(3,12,10,12);draw(1,17,2,17);draw(6,-1,6,-2)},
    K:()=>{stem(2,18);draw(4,10,11,0);draw(8,0,12,0);draw(6,8,10,18,3);
      draw(8,18,12,18);draw(10,1,10,2)},
    I:()=>stem(2),
    G:()=>{draw(1,4,1,14,3);draw(1,4,5,0,2);draw(2,5,5,1,2);draw(1,14,5,18,2);
      draw(2,13,6,18,2);draw(5,18,10,18);draw(5,0,10,0);draw(9,1,10,2,2);draw(11,0,11,5);
      draw(9,10,9,18,3);draw(7,10,12,10);draw(7,11,7,12);draw(11,18,11,20)}
  };
  for(const ch of "UNDERTAKING"){set[ch]();x+=widths[ch]+1}
  b(K,0,70,159,96);
  lock(0,0,72,159,143);
  for(const v of points){
    const i=v%160,j=v/160|0;
    if(!points.has(v+1)) d(D,i+1,j+1);
    if(!points.has(v+160))d(D,i,j+1);
  }
  for(const v of points){
    const i=v%160,j=v/160|0;
    const edge=!points.has(v-1),right=!points.has(v+1);
    d(j===73||j===74&&edge||j<84&&edge?F:j===83||j===84&&!edge||j>88&&right&&!edge?D:A,i,j);
    if(j===79&&!right)d(F,i,j);
  }
  function twice(fn){for(let side=0;side<2;++side)fn((p,i,j)=>d(p,side?159-i:i,j))}
  twice(dot=>{
    for(let x=4;x<75;x++){
      dot(D,x,69);dot(D,x,97);
      if(x<9 || (x>=57&&x<=70))dot(A,x,97);
    }
    for(let i=0;i<4;++i){dot(A,73+i,69-i);dot(A,75+i,97+i);dot(D,75+i,97-i)}
    for(let i=0;i<27;++i){dot(D,i+8,116);if(i%6===0)dot(A,i+8,116)}
    for(let i=0;i<3;++i){
      dot(A,35+i,116-i);dot(A,35+i,116+i);dot(A,40-i,116-i);dot(A,40-i,116+i);
    }
    if(buildLabel){
      for(let i=0;i<15;++i)dot(i%4?D:A,32+i,136);
      dot(A,48,136);dot(A,49,135);dot(A,49,137);dot(F,50,136);
    } else {
      for(let i=0;i<14;++i)dot(i%4?D:A,60+i,136);
      dot(A,75,136);dot(A,77,135);dot(A,77,137);dot(F,79,136);
    }
    dot(A,79,100);dot(F,79,99);dot(A,79,98);
  });
  const glyphs=new Map(readFileSync(new URL('../../assets/glyphs.txt',import.meta.url),'utf8')
    .trim().split(/\r?\n/).map(s=>s.split(' ')).map(([c,...lines])=>[c,lines]));
  function label(text,y,ink){
    const width=Array.from(text).reduce((n,c)=>n+(c===' '?5:glyphs.get(c)[0].length+1),-1);
    let ox=80-(width>>1);
    for(const c of text){
      if(c===' '){ox+=5;continue}
      let glyph=glyphs.get(c);
      glyph.forEach((line,k)=>Array.from(line).forEach((bit,i)=>{
        if(bit==='1')d(ink ?? (k<3?F:A),ox+i,y+k);
      }));
      ox+=glyph[0].length+1;
    }
  }
  label('ENTER',104);label('READ CODEX',120);
  if(buildLabel)label(buildLabel.toUpperCase(),133,F);
}
