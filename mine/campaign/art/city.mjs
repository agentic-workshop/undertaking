import {page,random} from './pens.mjs';

// From the gasworks balloon. Nine permanent addresses, with the city's
// tenements, bridges, lamps, spires and rail viaduct growing around them.
export function city(plan,age){
  if(plan.length!==9 || plan[4]!==4) throw Error('bad address book');
  const a=page(14,[
    age ? '211830 663653 b35860 ffa866' : '241933 633153 ad4561 f28463',
    '130f26 35233c 683453 99556c',
    '150f24 63324a b4564d ffc373',
    '120f24 392d50 7d536e c99486',
    '110f23 292743 495982 92a3b3',
    '110f22 153644 257177 78bbb0',
    '120d21 273947 18c499 b8ffbf'
  ]);
  const {dot:d,box:b,line:l,plane:f,oval:o,stamp:s,hatch:h,lock,cel}=a;
  const K=8,Z=9,V=10,R=11,C=13,B=14,G=15,P=17,S=18,L=19,U=21,N=22,Q=23,
    D=25,E=26,H=27,A=2,W=3,T=30,J=31;
  const rng=random(521);
  b(Z,0,0,159,111);
  b(5,0,0,159,13);b(6,0,2,159,5);
  for(let n=0;n<14;n++){let x=rng(162);l(5,x,1,x+rng(12),1)}
  for(let x=-4;x<160;x+=4) {
    const y=4+rng(6)-age,w=3+rng(3);
    b(V,x,y,x+w,24);b(5,x-1,y,x+w+1,y);d(7,x+1,y+2);
    if(rng(4)===0){l(Z,x,y+1,x+2,y-5,x+w,y+1);d(7,x+1,y-4)}
  }
  function lane(y){
    f(P,0,y+1,159,y-3,159,y+6,0,y+9);
    for(let j=0;j<131;j++){
      const x=rng(160),r=y+rng(8)-(x/50|0);
      b(rng(4)?Z:S,x,r,x+rng(5),r); if (j%3===0) d(K,x+1,r+1);
    }
    l(K,0,y+3,159,y);l(V,0,y+4,159,y+1);
    l(K,0,y+7,159,y+4);l(S,0,y+8,159,y+5);
    for(let i=2;i<157;i+=6){
      const t=y+5-(i/52|0);
      d(N,i,t);b(Z,i+1,t+1,i+4,t+1);d(K,i,t+1);d(S,i+2,t+2);
    }
  }
  lane(33);lane(67);lane(101);
  for(let x of [52,105]){
    f(17,x+5,5,x+9,8,x+7,111,x-7,111);
    for(let j=8;j<112;j+=2) {
      let xx=x+5-(j/15|0);b(rng(3)?Z:S,xx-2,j,xx+1+rng(3),j);
      if(j%4===0)d(L,xx+2,j);
    }
    l(K,x+4,8,x-6,111);l(S,x+6,9,x-4,111);l(K,x+9,5,x+6,111);
    for(let y of [37,71,105]){let xx=x+6-(y/15|0);
      for(let j=-2;j<=2;j+=2)l(L,xx-3,y+j,xx+4,y+j-1);}
  }
  // Quayside and a green reflection under the southern arches.
  b(U,0,104,159,111);
  for(let x=-2;x<164;x+=11){
    o(K,x,102,7,5);o(V,x,102,6,4);o(K,x,102,5,4);
    b(K,x-5,101,x+5,108);b(P,x+5,102,x+6,109);
    b(U,x-4,106,x+4,107);d(N,x+4,106);
  }
  for(let n=0;n<110;n++){
    const x=rng(160),y=106+rng(6);
    b([K,N,U,D,E][rng(5)],x,y,x+rng(5),y);
  }
  l(B,0,101,159,101);l(K,0,102,159,102);l(C,0,103,159,103);

  function lamp(x,y){
    b(K,x,y-6,x,y); b(V,x+1,y-4,x+1,y-1);b(K,x-1,y,x+1,y);
    o(K,x,y-6,2);b(A,x,y-7,x,y-6);d(W,x,y-7);d(B,x+1,y-6);
    d(B,x,y+1); d(C,x-1,y+2);
    b(C,x-2,y-5,x-1,y-4); d(B,x-1,y-6);d(G,x,y-5);
    b(B,x-2,y+1,x+1,y+1);d(G,x,y+1);d(C,x+2,y+2);
    if (y<100) lock(3,x,y-6);
  }
  function poplar(x,y,j){
    o(K,x+1,y-4,3,j);o(D,x,y-5,2,j-1);b(K,x,y-5,x,y+1);
    l(E,x-2,y-4,x-1,y-6,x-1,y-8);d(N,x+1,y-6);
    l(K,x-2,y,x+3,y);
  }
  function terrace(x,y,w,height,slate){
    const top=y-height;
    b(K,x,y-height,x+w+1,y);b(slate?P:C,x+1,top+2,x+w-2,y-1);
    b(slate?S:B,x+1,top+2,x+1,y-1);
    b(K,x-1,top-1,x+w+1,top+2);
    f(slate?U:Z,x,top,x+2,top-4,x+w-2,top-4,x+w,top);
    l(slate?N:V,x+1,top-1,x+3,top-4,x+w-3,top-4);
    b(K,x+2,top-6,x+3,top-4);d(B,x+2,top-6);
    b(slate?S:B,x,top+1,x+w-1,top+1);
    for(let k=2;k<w-1;k+=3){
      d(K,x+k,top-1);d(S,x+k,top);
      for(let t=top+3;t<y-1;t+=4){
        b(K,x+k,t,x+k+1,t+2);d((k+t)%3?G:P,x+k,t+1);
      }
    }
  }
  function block(x,y,w,height,brick=false){
    const left=x-w,right=x+w,top=y-height;
    b(K,left,top,right+1,y);b(brick?C:P,left+1,top+1,right-2,y-1);
    b(brick?B:S,left+1,top+1,left+1,y-1);b(Z,right-2,top+1,right-1,y-2);
    for(let i=left+3;i<=right-3;i+=4) {
      for(let j=top+2;j<=y-3;j+=5) {
        b(K,i,j,i+2,j+3);b((i+j)%3?G:S,i,j+1,i,j+2);
        d((i+j)%4?B:G,i+1,j+1);d(brick?B:S,i+1,j+3);
      }
    }
    for(let j=top+5;j<y-2;j+=5)l(brick?B:V,left+1,j,right-2,j);
    b(K,left-1,top-1,right+1,top);b(brick?G:L,left,top-1,right-1,top-1);
    b(K,left-1,y,right+1,y+1);b(C,left+1,y,right-2,y);
  }
  function roof(x,y,w,k,red=false){
    f(K,x-w-2,y,x-w+2,y-k,x+w-2,y-k,x+w+2,y);
    f(red?C:U,x-w,y-1,x-w+2,y-k+1,x+w-3,y-k+1,x+w,y-1);
    l(red?B:N,x-w+1,y-1,x-w+3,y-k+1,x+w-3,y-k+1);
    l(red?G:Q,x-w+3,y-k,x+w-4,y-k);
    for(let i=0;i<w*2-7;i+=2){
      const t=x-w+4+i;
      d(red?V:N,t,y-k+2);d(red?Z:K,t+1,y-k+3);
    }
    for(let i=x-w+4;i<x+w-2;i+=5){
      b(K,i-1,y-3,i+1,y-1);d(red?G:Q,i,y-2);
      l(red?B:S,i-1,y-3,i,y-4,i+1,y-3);
    }
  }
  function dome(x,y,w,r,glass){
    o(K,x,y,w,r);
    o(glass?D:P,x,y,w-1,r-1);
    o(glass?E:N,x-1,y-1,w-2,r-2);
    o(glass?D:U,x+2,y,w-4,r-2);
    for(let q of [-1,1]) {
      l(glass?H:Q,x+q,y-r+1,x+q*3,y-r+3,x+q*5,y-1);
      l(K,x+q*2,y-r+2,x+q*4,y-r+4,x+q*6,y);
    }
    for(let z=-2;z<=2;z+=2){
      b(glass?H:Q,x+z*2-1,y-5,x+z*2,y-5);d(glass?H:Q,x+z*2-1,y-4);
    }
    l(glass?H:Q,x,y-r,x,y-1);l(K,x-w+1,y-3,x+w-1,y-3);
    l(glass?E:S,x-w+1,y-2,x+w-1,y-2);
    b(K,x-2,y-r-2,x+2,y-r);b(B,x-1,y-r-2,x+1,y-r-2);
    d(G,x,y-r-3);
  }
  function chimney(x,y,height){
    f(K,x-3,y,x-2,y-height,x+2,y-height,x+3,y);
    b(C,x-1,y-height,x+1,y);b(B,x-1,y-height+1,x-1,y-1);
    b(K,x-3,y-height-1,x+3,y-height);b(G,x-2,y-height-1,x,y-height-1);
    for(let j=y-height+4;j<y;j+=5)b(Z,x-1,j,x+1,j);
    for(let i=0;i<height/3;i++){
      if(y-height-4-(i>>1)<(y>77?72:y>40?40:0)) break;
      o(S,x-i*2,y-height-3-(i>>1),1+(i>>1),1);
      b(V,x-i*2-2,y-height-2-(i>>1),x-i*2+1,y-height-2-(i>>1));
    }
  }
  function colonnade(x,y,w,h){
    b(K,x-w,y-h,x+w,y);
    for(let j=x-w+1;j<=x+w;j+=4){
      b(B,j,y-h+1,j+1,y-2); b(G,j,y-h+1,j,y-3);
      b(C,j-1,y-2,j+1,y-1);b(G,j,y-1,j+1,y-1);
      d(A,j+2,y-h+2);
    }
    b(K,x-w-2,y-h-2,x+w+2,y-h);
    b(G,x-w-1,y-h-2,x+w+1,y-h-2);
    for(let q=-1;q<=1;q++) b(q?C:G,x-w-2-q,y+q+1,x+w+2+q,y+q+1);
  }
  function wheel(x,y,r){
    o(K,x,y,r+1);o(B,x,y,r);o(K,x,y,r-1);
    for(let j=-1;j<=1;j++){
      l(C,x-r+1,y+j*(r-2),x+r-1,y-j*(r-2));
      l(C,x+j*(r-2),y-r+1,x-j*(r-2),y+r-1);
    }
    o(G,x,y,2);o(K,x,y,1);
    l(G,x-r,y,x-r+1,y-3,x-2,y-r,x+1,y-r);
  }

  for(let j=0;j<3;j++){
    const y=[21,58,90][j];
    for(let i=0;i<3;i++){
      const x=27+i*52,w=plan[i+j*3],bottom=y+10;
      o(K,x+3,bottom,19,2);b(P,x-16,bottom+2,x+17,bottom+2);
      if(age>0) {
        terrace(x-24,y+7,8,9+2*((i+j)%3),j%2);
        terrace(x+14,y+1,9,9+((i+j)%2)*3,(j+1)%2);
      } else {
        terrace(x+12,y+4,10,6,true);
        poplar(x-18,y+9,6);poplar(x+18,y+6,5);
        for(let t=0;t<5;t++) {
          d(S,x-19+t,y+8);d(P,x-16+t,y-7);d(V,x-22+t,y+4);
        }
        b(K,x-24,bottom-1,x-16,bottom-1);
        l(C,x+13,y+2,x+22,y+2);
      }
      if(age>1){
        terrace(x-17,y-2,12,9+(i&1),1);
        terrace(x+15,y+10,10,11+2*i,0);
        if (w===0 || w===2 || w===8)chimney(x+15,y-1,13);
        lamp(x+17,bottom+2);
      }
      switch(w){
      case 0: // Glassworks. Copper ribs and a glowing furnace.
        chimney(x-11,y+6,17+age*2);
        dome(x+2,y,9,8,true);
        block(x,y+10,15,10,true);
        for(let xx=x-8;xx<=x+10;xx+=5){
          o(K,xx,y+5,2,3);b(14,xx-1,y+5,xx+1,y+8);b(A,xx,y+4,xx,y+7);d(W,xx,y+7);
        }
        b(K,x-11,y+8,x+13,y+9);b(B,x-11,y+9,x+10,y+9);
        lock(6,x-3,y-7,x+6,y-3);
        break;
      case 1: // Physic Row, glazed arcade above a green cistern.
        roof(x,y-1,14,9,true);
        block(x,y+9,14,10);
        b(K,x-5,y-4,x+5,y+10);f(C,x-5,y-4,x,y-11,x+5,y-4);
        l(B,x-6,y-4,x,y-11,x+6,y-4);
        b(29,x-3,y-4,x+3,y+7);b(28,x-2,y-3,x+2,y+7);
        b(T,x-1,y-4,x+1,y+3);b(T,x-3,y-2,x+3,y);
        d(J,x,y-2);b(29,x-4,y+8,x+4,y+9);
        b(T,x-4,y+9,x+2,y+9);lock(7,x-2,y-3,x+2,y+2);
        break;
      case 2: // Engine hall, a flywheel between paired chimneys.
        chimney(x+9,y+6,19+age);chimney(x+3,y+4,13);
        for(let xx=x-14;xx<x+9;xx+=7){
          f(K,xx,y,xx+6,y-5,xx+6,y+3,xx,y+3);l(L,xx,y,xx+6,y-5);
        }
        block(x,y+10,14,8,true);
        wheel(x-3,y+2,7);
        lock(3,x-7,y-3,x+2,y+6);
        break;
      case 3: // Black twins flank the seal of the old cathedral chancery.
        roof(x,y+2,13,8);
        block(x,y+10,13,8);
        for(let dx of [-9,9]){
          const xx=x+dx;
          block(xx,y+9,3,14);
          f(K,xx-4,y-6,xx,y-17,xx+4,y-6);
          l(N,xx-3,y-7,xx,y-16,xx+1,y-10);
          d(G,xx,y-17);l(L,xx-2,y-8,xx,y-13);d(B,xx+1,y-3);
          b(S,xx-2,y,xx-2,y+8);d(G,xx,y+5);
          b(B,xx-1,y-5,xx+1,y-2);d(G,xx,y-4);
        }
        f(K,x-7,y+1,x,y-10,x+7,y+1);
        l(S,x-6,y,x,y-9,x+6,y);o(K,x,y-1,5);o(E,x,y-1,4);o(K,x,y-1,3);
        l(T,x-2,y-1,x,y-3,x+2,y-1,x,y+1,x-2,y-1);d(J,x,y-1);
        b(K,x-2,y+5,x+2,y+9);l(T,x,y+5,x,y+8);
        lock(7,x-3,y-4,x+3,y+1);
        break;
      case 4: // The great covered market. Awnings spread over the plaza.
        dome(x,y-1,12,10,true);
        block(x,y+8,16,9,true);
        for(let z=-3;z<=3;z++){
          const xx=x+z*5;
          b(K,xx-2,y+3,xx+2,y+9);
          b(z%2?B:G,xx-2,y+3,xx+1,y+6);d(W,xx,y+4);
          b(C,xx-1,y+7,xx+1,y+7);
          b(G,xx-1,y+8,xx+1,y+8);
        }
        for(let xx=-15;xx<=15;xx+=5) {
          b(K,x+xx-1,y+4,x+xx-1,y+9);b(B,x+xx,y+6,x+xx+2,y+6);
          b(K,x+xx,y+7,x+xx+2,y+7);d(G,x+xx+1,y+7);
        }
        for(let z=-1;z<=1;z+=2) {
          b(K,x+z*13,y-8,x+z*13,y+1);
          f(14,x+z*13,y-9,x+z*13-5,y-8,x+z*13,y-6);
        }
        lock(6,x-5,y-7,x+5,y-3);
        lock(3,x-12,y+3,x+12,y+8);
        break;
      case 5: // Council clock tower over the paired slate wings.
        roof(x,y,16,8,true);block(x,y+9,16,9);
        block(x,y+10,5,18,true);
        roof(x,y-9,6,5);
        b(K,x-1,y-18,x+1,y-12);d(G,x,y-18);
        o(K,x,y-4,5);o(B,x,y-4,4);o(W,x,y-4,3);
        l(K,x,y-7,x,y-4,x+2,y-3);
        b(K,x-2,y+4,x+2,y+9);b(G,x,y+4,x+1,y+7);
        lock(0,x-3,y-7,x+3,y-1);
        break;
      case 6: // Observatory over Orra College. An orrery pulls at the moon.
        dome(x-2,y+1,10,10,false);
        b(K,x-5,y-9,x+1,y-7);l(Q,x-3,y-8,x+6,y-14);
        l(N,x-2,y-7,x+7,y-13);l(K,x+4,y-15,x+8,y-11);d(W,x+6,y-14);
        block(x,y+9,14,8,true);
        colonnade(x,y+8,8,5);
        lock(5,x-6,y-9,x+5,y-3);
        break;
      case 7: // Exchange Bank, lantern glass between six full columns.
        roof(x,y-1,14,6);
        f(K,x-15,y-2,x,y-12,x+15,y-2);
        f(C,x-13,y-2,x,y-10,x+13,y-2);
        l(G,x-14,y-3,x,y-12,x+14,y-3);l(B,x-10,y-3,x,y-9,x+10,y-3);
        o(K,x,y-5,3);o(G,x,y-5,2);d(K,x,y-5);
        colonnade(x,y+8,12,9);
        for(let zz=-10;zz<=10;zz+=4) {
          d(K,x+zz,y+4);d(B,x+zz-1,y+6);
        }
        lock(3,x-9,y-6,x+9,y+7);
        break;
      case 8: // Cinder Club, dark champagne windows and a curved mansard.
        roof(x,y-2,13,9,true);
        block(x,y+10,13,12,true);
        for(let i=-1;i<=1;i++) {
          const xx=x+i*7;
          o(K,xx,y,3,4);o(C,xx,y,2,3);
          b(G,xx-1,y-2,xx,y+1);d(W,xx,y-2);
          b(K,xx-2,y+4,xx+2,y+5);d(B,xx-1,y+4);
        }
        for(let i=-1;i<=1;i++){
          const xx=x+i*7;
          b(C,xx-2,y,xx+2,y);b(K,xx,y-2,xx,y+2);
          d(G,xx+1,y-1); d(B,xx+1,y+1);
        }
        b(K,x-14,y+3,x+14,y+4);
        for(let xx=x-13;xx<=x+13;xx+=3)d(B,xx,y+3);
        b(K,x-4,y+6,x+4,y+10);b(G,x-2,y+7,x+2,y+9);
        b(K,x,y+7,x,y+10);lock(3,x-8,y-3,x+8,y+4);
        break;
      }
      lamp(x-15,bottom+2);
      if(age>0)lamp(x+14,bottom+2);
    }
  }
  if(age>1){
    l(K,0,71,159,68);l(B,0,72,159,69);
    for(let x=2;x<160;x+=6)l(K,x,70-(x/60|0),x,73-(x/60|0));
    s(104,62,[0,9,14,15,3],
      '..0000000000000.','.022222222222220','0010110110110100','0140440440440410','0130330330330310',
      '0211111111111120','0222222222222220','.00000000000000.','..00........00..');
  }
  // A pair of passers-by and the signal on the bridge.
  function walkers(x,y,c){
    b(K,x,y-3,x+1,y);d(c,x,y-3);d(C,x+1,y-1);d(K,x,y+1);
  }
  walkers(58,39,15);walkers(51,73,14);walkers(99,99,7);
  cel(1,()=>{d(Z,58,40);d(K,59,40);d(B,58,37);d(3,12,24);d(3,64,24);d(3,116,24)});
  cel(2,()=>{d(Z,51,74);d(K,52,74);d(3,12,61);d(3,64,61);d(3,116,61)});
  cel(4,()=>{d(E,78,48);d(H,79,48);d(H,83,51);d(S,82,50);d(T,79,45)});
  return a.finish();
}
