// The Ward Engine. Draw and pack the two native 160×80 inspection plates.
// From mine/, run node campaign/art/works.mjs build/campaign. Add --proof
// for unscaled P6 sheets of the selectors, locks and fittings.
import assert from 'node:assert/strict';
import {mkdirSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {page} from '../../house/art/ink.mjs';
import {atlas, bgr, decode, sheet} from '../mine/press.mjs';

const out = process.argv[2] || 'build/campaign';
mkdirSync(out, {recursive:true});
const proof = process.argv.includes('--proof');
const save = (name, data) => writeFileSync(join(out, name), data);
const ramps = [
  '100d20 25203c 4a4863 85869a', // cold iron
  '120f20 452437 945039 d38a48', // bronze
  '160d20 722038 e33a61 ffafa1', // ichor
  '100f21 1b4651 00bd99 84ffce', // spirit light
  '101026 364867 78b5c3 efffee', // cut crystal
  '170e21 922e39 fc6a31 ffdd70', // hot coals
  '100e26 5d3665 b66e9d ffe8cd', // wine glass
];
const K=4, V=5, S=6, L=7, U=9, B=10, G=11, R=13, P=14, F=15;
const D=17, M=18, N=19, I=21, T=22, W=23, C=25, H=26, Y=27;
const Q=29, J=30, X=31, O=1, A=2, E=3;

// Engraved enamel tags. The small capitals leave room for the actual
// paths. Each name also appears in full House lettering under the glass.
const enamel = {
  A:'25755', C:'34443', D:'65556', E:'74647', G:'34757', H:'55755',
  I:'72227', L:'44447', N:'9db99', O:'25552', R:'65655', S:'34216',
  T:'72222',
};
function label(a, x, y, word) {
  const left=x-2*word.length;
  a.box(K,left-2,y-1,x+2*word.length,y+5);
  let x0=left;
  for(const key of word){
    assert(enamel[key],key);
    const width=key==='N'?4:3;
    [...enamel[key]].forEach((bits,j)=>{
      for(let i=0;i<width;i++)if(parseInt(bits,16)&(1<<(width-1-i)))a.dot(W,x0+i,y+j);
    });
    x0+=width+1;
  }
}

function cog(a,x,y,r,c=V,edge=S,inner=K) {
  for(let i=0;i<16;i++){
    const angle=i*Math.PI/8,u=Math.round(x+r*Math.cos(angle)),v=Math.round(y+r*Math.sin(angle));
    a.box(c,u-1,v-1,u+1,v+1);
  }
  a.oval(c,x,y,r-1);
  a.oval(inner,x,y,r-3);
  for(let i=0;i<6;i++){
    const angle=i*Math.PI/3;
    a.line(c,x,y,Math.round(x+(r-2)*Math.cos(angle)),Math.round(y+(r-2)*Math.sin(angle)));
  }
  a.oval(c,x,y,3);a.oval(inner,x,y,1);a.line(edge,x-2,y-2,x,y-2);
  a.line(edge,x-r+2,y-4,x-r+4,y-6);
}

function rivet(a,x,y,iron=false){
  a.box(K,x-1,y-1,x+1,y+1);
  a.box(iron?S:B,x-1,y-1,x,y);a.dot(iron?L:G,x-1,y-1);
}

// One cell per good in trade.c order. The two reagents have separate
// inlets on the casting. Cinder also travels along the overhead return.
const centers=[[16,12],[16,36],[16,60],[56,24],[56,56],[96,24],[144,40]];
const names=['CINDER','SALT','ICHOR','GLASS','TONIC','COIL','SEAL'];
const pipes=[
  [0,3,[25,12,31,12,39,20,45,20]],
  [1,3,[25,34,32,34,38,28,45,28]],
  [1,4,[25,39,30,39,43,52,45,52]],
  [2,4,[25,60,45,60]],
  [3,5,[66,28,85,28]],
  [0,5,[24,8,29,8,33,4,75,4,84,13,84,18,86,20]],
  [5,6,[106,24,119,24,131,36,133,36]],
  [4,6,[66,56,119,56,131,44,133,44]]
];

function socket(a,i) {
  const [x,y]=centers[i];
  const {dot:d,box:b,line:l,plane:f,oval:o}=a;
  o(K,x,y,11,10);o(B,x,y,10,9);o(U,x,y+1,10,8);
  l(G,x-8,y-5,x-5,y-8,x-3,y-8);l(G,x+3,y-8,x+5,y-8,x+8,y-5);
  b(B,x-10,y-2,x+10,y+2);o(K,x,y,9,8);o(V,x,y,8,7);o(K,x,y-1,8,7);
  for(const u of [x-10,x+9]){b(B,u,y-2,u+1,y+2);b(G,u,y-2,u+1,y-2);d(U,u+1,y+2)}
  if(i===0){ // A cracked cinder with a hot seam and a coal spark.
    f(C,9,14,11,9,14,8,18,9,20,11,22,14,20,17,14,18);
    f(H,10,13,12,9,14,9,12,11,14,12);
    f(K,10,14,14,13,17,11,16,14,20,15,16,17);
    l(H,11,15,14,14,15,12,16,12,17,10,20,12);
    l(Y,13,15,15,14,15,13);l(H,17,15,19,14,21,16);
    d(Y,12,11);d(Y,19,11);d(H,16,7);d(Y,19,6);d(H,13,6);d(Y,19,16);
  }else if(i===1){ // Salt cleaves into cubic faces.
    f(I,10,35,14,33,16,30,21,32,20,37,22,39,17,42,11,40);
    f(W,13,32,17,30,21,32,17,34);
    f(T,17,35,21,33,20,37,17,38);
    f(W,10,36,13,34,17,36,14,38);
    b(T,10,37,12,39);d(I,11,39);l(W,14,38,14,41);
    l(T,15,39,17,38,18,40,16,41);d(W,21,39);d(W,12,31);
  }else if(i===2){ // A standing drop, with a second reflected pool.
    o(R,x,y+5,6,1);o(P,x,y+1,5,4);f(P,11,60,14,57,16,53,17,56,21,60);
    f(R,16,56,20,60,20,62,18,64,14,64,17,61);
    l(F,15,57,13,60,13,62);d(F,14,60);d(F,16,55);
    d(F,18,62);l(P,17,64,19,63);l(F,12,65,14,65);d(P,21,56);d(F,11,57);
  }else if(i===3){ // Thin-walled drinking glass.
    f(I,50,18,62,18,60,25,57,27,57,29,60,30,52,30,55,29,55,27,52,25);
    l(W,51,19,53,25,56,27,59,25,61,19);
    l(T,52,20,60,20);l(T,54,24,58,21);l(W,53,30,59,30);
    b(W,56,27,56,30);l(W,51,18,61,18);d(T,57,25);l(W,54,20,54,22);
  }else if(i===4){ // Corked apothecary's globe.
    o(D,x,58,6,5);o(K,x,58,5,4);b(D,54,51,58,55);b(K,55,52,57,54);
    l(T,54,52,54,53,51,56,51,60);l(T,58,52,58,54,61,57,61,60,59,62);
    b(N,54,51,58,51);b(M,55,49,57,50);d(N,55,49);
    o(M,x,59,4,3);b(M,52,57,60,59);l(N,53,57,55,58,58,57,60,57);
    l(N,52,56,53,55);d(N,55,60);d(N,58,59);d(M,56,55);
  }else if(i===5){ // Copper wire wound around an iron spool.
    b(O,93,17,98,30);b(A,94,17,95,30);
    for(let u=0;u<4;u++){
      const v=19+3*u;
      l(O,90,v+1,92,v+2,100,v,101,v);
      l(A,90,v,92,v+1,100,v-1,101,v);
      l(E,92,v,95,v-1);d(E,99,v-1);
    }
    b(O,92,30,100,30);b(A,92,29,94,29);d(E,94,17);
  }else{ // Wax and two tails of ribbon.
    f(R,141,39,148,39,150,47,147,46,146,48,144,43,141,48,140,46,138,46);
    l(P,141,42,140,45);l(P,146,42,148,45);
    o(P,144,38,6,5);o(F,144,38,5,4);o(R,144,38,4,3);
    l(F,141,37,144,39,147,37);l(P,141,39,144,40,147,39);b(F,144,37,144,40);
    d(F,144,42);d(P,141,35);
  }
  label(a,x,y+9,names[i]);
}

function chart(){
  const a=page(10,ramps);
  const {dot:d,box:b,line:l,plane:f,oval:o}=a;
  b(K,0,0,159,79);
  // A dimly glazed case, with the winding gears behind the instrument.
  for(let x=0;x<160;x+=16){
    l(V,x,1,x,79);l(V,x+3,1,x+3,79);
    for(let y=6;y<79;y+=21){d(S,x+1,y);d(V,x+1,y+1)}
  }
  for(const [x,y,r] of [[40,65,13],[111,44,8],[93,58,13],[74,17,7],[78,70,10],[137,12,13],[112,7,10],[146,72,16]])cog(a,x,y,r);
  // Galvanometer in the spandrel.
  o(U,138,10,15,13);o(B,138,10,13,12);o(K,138,10,12,11);o(V,138,10,10,9);
  for(let j=0;j<9;j++){
    const u=j*Math.PI/8;
    d(G,138+Math.round(9*Math.cos(u)),13-Math.round(9*Math.sin(u)));
  }
  l(B,134,16,142,16);l(E,138,12,144,5);o(K,138,12,2);o(G,138,12,1);
  l(S,130,8,134,4,136,4);
  for(const x of [2,157]){
    b(U,x-1,1,x+1,78);l(B,x,1,x,78);
    for(let j=4;j<80;j+=12)rivet(a,x,j);
  }
  for(let y of [0,78]){b(U,1,y,158,y+1);b(B,3,y,156,y)}
  // Four rain collectors beneath the long feed.
  for(let x=77;x<=119;x+=14){
    b(K,x-4,62,x+5,77);b(B,x-3,62,x+3,76);b(V,x-2,63,x+2,75);
    b(D,x-2,63,x+2,73);l(M,x-1,64,x-1,71);d(N,x-1,64);
    l(U,x-4,66,x+4,66);b(U,x-4,72,x+4,74);l(B,x-2,72,x+3,72);
    d(M,x+1,69);d(N,x+1,68);
  }
  // The copper distributor catches a little light at its lip.
  b(K,69,75,127,77);b(B,70,75,127,75);b(U,70,76,127,77);
  for(let x=70;x<=126;x+=14)rivet(a,x,76);
  for(let y of [7,24,68]){
    const x=y===7?99:y===24?131:41;
    l(B,x-5,y,x-2,y,x,y-2,x+2,y,x+5,y);
    l(U,x-4,y+1,x,y+3,x+4,y+1);d(G,x,y);
  }
  l(U,76,42,83,42,92,50,97,50,105,42,111,42);
  for(let x of [84,94,104]){d(B,x,43);d(G,x+1,42)}
  // Raised pipe sleeves have a recessed channel, so bright path ink has
  // a continuous dark bed in which to travel.
  for(const [,,route] of pipes){
    for(let r=3;r>=0;r--)for(let j=-r;j<=r;j++)for(let i=-r;i<=r;i++){
      if(Math.max(Math.abs(i),Math.abs(j))!==r)continue;
      l(r===3?K:r===2?U:r===1?B:O,...route.map((v,n)=>v+(n&1?j:i)));
    }
    l(K,...route);
  }
  for(const [x,y] of [[29,12],[42,20],[42,28],[29,34],[28,39],[35,60],[46,4],[67,4],[74,28],[113,24],[74,56],[113,56]]){
    b(K,x-1,y-3,x+1,y+3);b(B,x,y-3,x,y+3);b(G,x,y-3,x,y-2);d(U,x,y+3);l(K,x-1,y,x+1,y);
  }
  for(let i=0;i<7;i++)socket(a,i);
  return a.finish();
}
const diagram=chart();
if(proof)save('chart.ppm',Buffer.concat([Buffer.from('P6\n160 80\n255\n'),diagram.image]));

// Independent palettes for the sight, flowing reagents, warning and fittings.
// Two phases share patterns. Only their palette number changes in OAM.
const glaze=[
  '000000 08735f 93ffd9 11cfa4', // 3
  '000000 103139 11cfa4 93ffd9', // 4
  '000000 170f21 fca428 fffcd9', // 5
  '000000 170e20 fd376a ffe8c7', // 6
  '000000 8b452c f8af4e ffffc4', // 7
].map(r=>r.split(' ').map(bgr));
const pool=atlas(112);
function picture(...rows){
  assert(rows.length===8 && rows.every(row=>row.length===8));
  return [...rows.join('')].map(c=>c==='.'?0:Number(c));
}
function object(x,y,pixels,pal,flip=0){
  const word=pool.add(pixels);
  return [y+16,x+8,16+(word&2047),pal|(((word>>9)&96)^flip)];
}
const corner=picture(
  '..111111', '.1333331', '1322211.', '13211...',
  '1321....', '131.....', '131.....', '11......');
const badge=picture(
  '..1111..', '.133331.', '.131131.', '11322311',
  '13233221', '13211221', '13222221', '.111111.');
const reagent=picture(
  '........', '...11...', '..1221..', '.123321.',
  '.123321.', '..1221..', '...11...', '........');
function focus(x,y,w,h){
  return [object(x-w,y-h,corner,5),object(x+w-8,y-h,corner,5,32),
          object(x-w,y+h-8,corner,5,64),object(x+w-8,y+h-8,corner,5,96)];
}

function routeTiles(route){
  const path=sheet(160,80);
  path.line(1,...route);
  const end=route.length-2;
  const x=route[end],y=route[end+1];
  for(let j=0;j<80;j++)for(let i=0;i<160;i++){
    if(path.ink[j*160+i]){
      const wave=(i+(j>>2))%7;
      path.dot(wave<2?2:wave<4?1:3,i,j);
    }
  }
  path.line(2,x-4,y-2,x-2,y,x-4,y+2);
  const cells=[];
  for(let v=0;v<80;v+=8)for(let u=0;u<160;u+=8){
    const pixels=path.read(u,v);
    if(pixels.some(Boolean))cells.push(object(u,v,pixels,3));
  }
  return cells;
}
const pathCells=pipes.map(([,,r])=>routeTiles(r));
const lockMarks=centers.map(([x,y])=>object(x+6,y-8,badge,6));
const flows=centers.map(([x,y],i)=>{
  const list=focus(x,y,14,10);
  for(const [n,[src,dst]] of pipes.entries()){
    if((i<3?src:dst)!==i)continue;
    list.push(...pathCells[n]);
    const [u,v]=centers[i<3?dst:src];
    list.push(object(u-13,v-8,reagent,3));
  }
  return list;
});

// The proof uses the final native patterns, flips and palettes, including OBJ
// priority order. Check the full vertical extent of every object on the LCD.
function compose(art,objects,phase=0){
  const frame=Buffer.from(art.image),counts=Array(144).fill(0);
  for(const [y,x,tile,attr] of [...objects].reverse()){
    const pixels=decode(pool.data[tile-16],(attr&96)<<9);
    const palette=glaze[(attr&7)-3+((attr&7)===3?phase:0)];
    for(let j=0;j<8;j++)counts[y-16+j]++;
    for(let i=0;i<64;i++){
      const v=pixels[i];
      if(!v)continue;
      const pos=x-8+i%8+160*(y-16+(i>>3));
      assert(pos>=0 && pos<12800,'clipped object');
      for(let c=0;c<3;c++)frame[pos*3+c]=(palette[v]>>(5*c)&31)*8;
    }
  }
  const peak=Math.max(...counts);
  assert(objects.length<=35 && peak<=10,'OAM overflow');
  return frame;
}
function contact(name,images,cols=2){
  assert(!(images.length%cols));
  const rows=images.length/cols,data=[Buffer.from('P6\n'+160*cols+' '+80*rows+'\n255\n')];
  for(let row=0;row<rows;row++)for(let y=0;y<80;y++)for(let x=0;x<cols;x++){
    data.push(images[row*cols+x].subarray(y*480,y*480+480));
  }
  save(name+'.ppm',Buffer.concat(data));
}
if(proof){
  const frames=flows.map(objects=>compose(diagram,[...lockMarks.slice(5),...objects]));
  frames.push(compose(diagram,flows[6],1));
  contact('flow',frames);
}

// The two socket doors, steps, cast legs and sight glasses are one common
// frame. Only the eight center columns of the Window change between shops.
function doors(a){
  const {dot:d,box:b,line:l,plane:f,oval:o,hatch:h}=a;
  b(K,0,0,159,79);
  for(const x of [24,136]){
    // Fluted columns below a glazed clerestory.
    b(V,x-24,1,x+23,79);
    for(let u=x-20;u<x+21;u+=10){
      b(K,u-3,4,u+3,21);b(S,u-2,6,u+2,18);
      l(V,u-1,7,u-1,17);l(I,u-2,9,u+2,5);l(K,u,6,u,21);
      b(K,u-2,10,u+2,10);b(K,u-2,14,u+2,14);
      l(U,u-4,75,u-4,54,u+3,46);l(K,u-2,72,u-2,61);
    }
    for(let v of [5,11,16,24])l(K,x-20,v+4,x-9,v,x+9,v,x+20,v+4);
    for(const s of [-1,1]){
      const u=x+21*s;
      b(K,u-2,2,u+2,71);b(U,u-1,1,u+1,70);l(B,u-1,4,u-1,69);
      for(let v of [8,20,34,47,58,66]){
        b(K,u-2,v,u+2,v+3);b(B,u-2,v,u+2,v+1);l(G,u-1,v,u,v);
        d(U,u-1,v+2);
      }
    }
    // A bank of vents and diagonal gussets bears the collar's weight.
    b(K,x-16,50,x+16,69);
    for(let j=-14;j<=14;j+=4){
      l(S,x+j,52,x+j,66);l(V,x+j+1,52,x+j+1,67);
    }
    for(const s of [-1,1]){
      f(U,x+18*s,44,x+18*s,72,x+11*s,72,x+6*s,48);
      l(B,x+15*s,48,x+15*s,65,x+12*s,65,x+10*s,56);
      l(G,x+14*s,52,x+14*s,60);rivet(a,x+13*s,63);
    }
    b(K,x-19,67,x+19,75);b(B,x-18,68,x+18,72);b(U,x-18,69,x+18,72);
    b(K,x-16,69,x+16,71);l(G,x-18,68,x-10,68);
    for(let j=-14;j<=14;j+=4)l(B,x+j,69,x+j,71);
    b(U,x-19,73,x+19,74);l(B,x-16,73,x+16,73);
    l(U,x-22,79,x-20,76,x+20,76,x+22,79);
    b(B,x-18,77,x+18,77);b(K,x-15,78,x+15,78);
    // Condensation in the two high windows.
    for(let j of [-1,1]){
      const u=x+8*j;
      b(D,u-1,10,u+1,14);l(M,u-1,11,u-1,13);d(N,u-1,11);
      l(K,u-3,15,u+3,15);
    }
    // Twin concentric rings beveled in alternating directions.
    o(K,x,36,20);o(U,x,36,19);o(B,x,35,18);o(G,x,34,17);
    o(B,x,36,18);o(U,x,37,17);o(K,x,36,16);
    o(B,x,36,15);o(U,x,35,14);o(K,x,36,13);
    o(V,x,36,12);o(K,x,35,12);o(V,x,36,9);o(K,x,35,9);
    for(let i=0;i<16;i++){
      const u=Math.round(17*Math.cos(i*Math.PI/8)),v=Math.round(17*Math.sin(i*Math.PI/8));
      if(i%2)rivet(a,x+u,36+v);
      else {
        d(G,x+u,36+v-1);d(U,x+u,36+v);
      }
    }
    for(let j of [-1,1]){
      const u=x+j*12;
      b(K,u-2,32,u+2,40);b(U,u-1,33,u+2,39);b(B,u-1,33,u+1,35);
      b(G,u-1,33,u+1,33);b(K,u-1,35,u+1,36);d(B,u,38);
    }
    for(let v of [24,45]){
      b(K,x-4,v,x+4,v+2);l(B,x-2,v+1,x+2,v+1);
    }
    l(G,x-15,25,x-10,20,x-7,20);l(B,x+6,19,x+10,20,x+14,24);
    d(G,x+10,20);d(G,x-16,28);l(B,x-9,46,x-6,48);
    // The installed machine covers this empty four-stud seat.
    o(V,x,36,5);o(K,x,36,4);
    for(let j of [-1,1])for(let k of [-1,1])rivet(a,x+j*4,36+k*4,true);
    l(S,x-2,36,x+2,36);l(S,x,34,x,38);
    // Roman numerals on the lock plate.
    b(K,x-8,55,x+8,67);b(B,x-6,56,x+6,65);b(U,x-5,57,x+5,65);
    b(K,x-5,57,x+5,64);
    for(let j of x===24?[0]:[-2,2]){
      l(G,x+j,58,x+j,63);l(E,x+j-1,58,x+j+1,58);l(G,x+j-1,63,x+j+1,63);
    }
    // A dark pilot light at the base and brass header up top.
    o(K,x,71,5,3);o(U,x,71,4,2);o(K,x,71,3,2);d(S,x-1,70);
    b(U,x-23,0,x+22,2);l(B,x-21,1,x+20,1);
    for(let j of [-15,15])rivet(a,x+j,2);
    f(K,x-14,2,x+14,2,x+8,8,x-8,8);l(U,x-11,3,x-7,7,x+7,7,x+11,3);
    b(V,x-7,2,x+7,5);
    for(let j=-6;j<7;j+=3)l(S,x+j,3,x+j+1,4);
  }
}

function surround(a){
  const {box:b,line:l,dot:d}=a;
  // Foundation, coursed brickwork, and the join between wards and frame.
  b(K,48,0,111,79);
  for(let j=0;j<13;j++)for(let i=-1;i<6;i++){
    const x=49+i*12+(j%2)*6,y=1+j*6;
    const u=Math.max(48,x),v=Math.min(111,x+10);
    if(v<=u)continue;
    b(V,u,y,v,y+4);l(U,u,y,v,y);d(S,u,y+1);
    if((i+j)%3===0)l(K,u,y+1,u+1,y+1);
  }
  for(const x of [50,109]){
    b(K,x-2,0,x+2,79);b(U,x-1,0,x+1,79);l(B,x-1,0,x-1,78);
    for(let y of [5,16,31,55,68,75])rivet(a,x,y);
  }
}

function footing(a){
  const {box:b,line:l,dot:d}=a;
  b(K,51,66,108,79);b(U,52,67,107,77);b(B,53,67,106,68);
  l(G,55,67,73,67);l(G,86,67,98,67);
  b(K,56,69,103,75);b(V,58,70,101,74);
  for(let x=60;x<101;x+=4){l(K,x,70,x,74);l(S,x+1,70,x+1,73)}
  for(let x of [54,105])rivet(a,x,72);
  b(B,53,76,106,76);l(U,51,78,108,78);
}

function furnace(a){
  const {box:b,line:l,plane:f,oval:o,dot:d,hatch:h,cel}=a;
  for(const x of [60,79,98]){
    b(K,x-6,0,x+6,28);b(U,x-4,0,x+5,29);b(B,x-3,0,x,26);
    l(G,x-3,0,x-3,22);l(K,x+3,0,x+3,22);
    for(const y of [3,11]){
      b(K,x-6,y,x+6,y+2);b(B,x-5,y,x+5,y+1);l(G,x-5,y,x,y);d(U,x+2,y+1);
    }
  }
  f(K,52,68,52,29,65,15,94,15,107,29,107,68);
  f(U,54,66,54,30,66,17,93,17,105,30,105,66);
  for(let j=0;j<6;j++){
    const y=31+j*6;
    b(B,54,y,105,y);l(K,54,y+5,105,y+5);
    for(let x=58+j%2*4;x<105;x+=8)l(K,x,y,x,y+5);
  }
  // Firebox and its thick, jointed fireclay arch.
  o(K,80,44,23,21);b(K,57,44,103,66);
  o(B,80,44,21,19);b(B,59,44,101,65);
  for(let j=0;j<13;j++){
    const t=j*Math.PI/12;
    l(U,80+Math.round(20*Math.cos(t)),44-Math.round(18*Math.sin(t)),
        80+Math.round(15*Math.cos(t)),44-Math.round(14*Math.sin(t)));
  }
  o(U,80,45,18,17);b(U,62,45,98,65);o(K,80,45,16);b(K,64,45,96,63);
  o(C,80,47,15);b(C,65,46,95,62);
  for(let j=0;j<3;j++)for(let x=66;x<94;x+=7)l(U,x,48+4*j,x+5,48+4*j);
  f(H,65,61,65,47,68,52,69,43,74,50,76,40,80,46,87,36,88,47,92,43,92,52,95,50,95,62);
  f(Y,67,61,68,53,71,59,73,47,76,53,79,49,84,51,87,43,89,55,93,50,92,60);
  for(let x=64;x<99;x+=6){b(K,x,58,x+2,63);l(C,x,57,x+2,57);d(Y,x+1,56)}
  // Gather on a blowpipe suspended over the flame.
  l(K,60,17,81,40);l(K,62,16,83,39);l(G,61,16,82,39);l(K,60,14,82,37);
  o(K,81,43,8,9);o(D,81,43,7,8);o(M,81,44,6,6);o(D,82,43,5,5);
  l(N,76,43,77,40,80,38);l(N,78,46,81,48,85,47);d(N,84,41);
  l(M,78,37,80,36,82,37);d(N,78,40);d(M,83,42);
  b(K,58,61,102,65);b(B,59,61,101,62);l(Y,68,61,91,61);
  for(let x of [61,98])rivet(a,x,64);
  cel(1,()=>{l(H,69,48,71,52,69,53);d(Y,70,51);l(Y,72,51,73,48);l(C,89,45,91,42);d(Y,91,48)});
  cel(2,()=>{d(N,82,42);d(N,83,42);l(M,83,47,85,46);d(D,84,41)});
}

function retort(a){
  const {dot:d,box:b,line:l,plane:f,oval:o,cel}=a;
  // Condenser, back pressure pipe and four turns of copper worm.
  f(K,52,48,52,15,61,6,93,6,104,15,104,48);
  l(B,56,37,56,17,64,9,90,9,101,20,101,42);l(G,55,24,55,16,63,8,71,8);
  b(U,91,17,104,61);b(K,93,19,102,57);b(D,96,20,99,56);l(M,97,20,97,55);
  for(let j=0;j<5;j++){
    const y=20+j*6;
    l(K,91,y+5,103,y,104,y+1);l(B,91,y+4,103,y-1,104,y);
    l(G,93,y+3,99,y);l(U,91,y+5,102,y+1);d(A,95,y+2);
  }
  b(K,90,15,105,18);b(B,91,15,104,16);l(G,94,15,98,15);
  b(K,91,50,104,53);b(B,92,50,103,51);l(G,92,50,97,50);
  o(D,98,61,5,5);l(M,97,57,94,60,95,64,101,64,102,59);b(N,96,62,100,63);d(N,98,55);
  // Spherical alembic, clamped at the neck.
  o(K,74,43,20,19);o(I,74,43,18,18);o(D,74,43,17,17);o(K,74,43,16,16);
  b(K,65,11,81,33);b(I,66,10,80,30);b(D,67,11,79,31);b(K,69,13,77,32);
  f(D,58,39,68,38,75,41,86,38,90,38,89,50,84,56,76,60,67,58,60,51);
  f(M,59,42,65,40,73,43,82,41,89,42,88,49,85,53,74,58,64,54,60,49);
  l(N,59,40,65,39,75,42,82,40,89,40);
  l(T,58,37,61,32,66,28,67,22);l(W,59,36,62,32,64,31);l(T,80,25,81,28,86,32,89,37);
  l(N,60,45,62,50,66,54);l(N,84,53,88,47,88,44);
  for(let [x,y] of [[63,44],[67,47],[73,52],[81,46],[78,38],[72,34],[77,31],[85,49]]){
    o(D,x,y,1);d(N,x,y-1);
  }
  for(let y of [12,22]){b(K,63,y,83,y+4);b(B,64,y+1,82,y+3);l(G,65,y+1,74,y+1);rivet(a,78,y+2)}
  b(K,69,4,77,12);b(U,70,4,76,11);l(B,71,4,71,11);b(B,68,4,78,6);l(G,69,4,74,4);
  l(M,70,17,70,21);l(T,78,17,78,21);d(W,70,18);
  for(let x of [60,85]){b(K,x,55,x+3,67);b(B,x,56,x+1,65);d(G,x,57)}
  b(K,60,61,88,66);b(B,61,61,87,62);l(G,66,61,78,61);
  b(R,67,63,81,65);l(H,69,63,80,63);
  cel(1,()=>{d(N,68,45);d(N,74,50);d(N,62,42);d(D,67,46);d(D,73,51);d(N,84,45)});
  cel(2,()=>{o(M,75,31,1);d(N,74,30);d(N,79,35);d(T,98,54);d(N,98,56)});
}

function dynamo(a){
  const {dot:d,box:b,line:l,plane:f,oval:o,cel}=a;
  for(const x of [60,99]){
    b(K,x-6,5,x+6,65);b(B,x-4,4,x+4,65);
    for(let i=0;i<14;i++){
      const y=8+i*4;
      b(K,x-6,y,x+6,y+3);b(B,x-6,y,x+6,y+1);l(G,x-5,y,x,y);l(U,x+2,y+1,x+4,y+1);
    }
    b(U,x-4,1,x+4,6);l(G,x-3,1,x+2,1);
  }
  f(K,55,66,68,48,93,48,104,66);
  f(B,59,66,70,48,90,48,100,66);b(U,67,53,94,65);
  // The outer stator is cut into eight separate arc segments.
  o(K,80,34,26);o(B,80,34,24);o(U,80,34,23);o(K,80,34,20);
  for(let i=0;i<16;i++){
    const t=i*Math.PI/8,xy=r=>[80+Math.round(r*Math.cos(t)),34+Math.round(r*Math.sin(t))];
    if(i%2)rivet(a,...xy(22));else l(K,...xy(25),...xy(20));
  }
  o(S,80,34,19);o(V,80,34,18);o(K,80,34,16);
  cog(a,80,34,14,I,T,V);
  for(let j of [-1,1]){
    for(let i of [-1,1]){
      b(K,80+14*j-3,34+13*i-4,80+14*j+3,34+13*i+4);
      b(I,80+14*j-2,34+13*i-3,80+14*j+2,34+13*i+3);
      l(T,80+14*j-1,34+13*i-3,80+14*j-1,34+13*i+1);
    }
  }
  o(K,80,34,9);o(D,80,34,8);o(M,80,34,6);o(K,80,34,5);
  f(N,77,29,82,29,79,34,83,33,77,41,79,36,76,36);
  for(let x of [70,77,84,91]){
    b(K,x-1,58,x+2,65);l(B,x,59,x,65);d(G,x,60);
  }
  l(M,63,33,67,31,66,34,72,32);l(N,68,34,70,33);
  l(M,88,36,94,32,93,36,97,33);d(N,92,35);
  cel(1,()=>{
    l(D,63,33,67,31,66,34,72,32);l(N,63,30,67,34,69,32,72,35);
    l(N,88,32,92,34,94,31,96,35);d(M,93,36);
  });
  cel(2,()=>{d(N,78,27);d(N,79,27);d(N,81,39);d(N,83,37);d(N,82,36)});
}

function press(a){
  const {dot:d,box:b,line:l,plane:f,oval:o,cel}=a;
  // Crown finial and the iron arch of the fly press.
  f(K,53,26,60,12,75,6,84,6,100,12,106,26);
  f(B,56,23,62,14,76,8,84,8,97,14,104,23);
  f(U,59,23,65,15,77,10,83,10,95,15,100,23);
  f(G,72,5,77,9,80,2,83,9,89,5,86,13,74,13);
  for(let x of [72,80,88])o(E,x,x===80?2:5,1);
  l(E,75,12,85,12);l(R,80,8,80,10);d(F,80,9);
  l(K,76,10,78,11,80,8,82,11,85,9);d(E,80,3);
  for(let x of [59,100]){
    b(K,x-6,20,x+6,67);b(B,x-4,24,x+4,65);b(U,x-1,27,x+3,61);
    l(G,x-3,28,x-3,61);l(K,x+2,30,x+2,60);
    for(let y of [20,26,55,61]){
      b(K,x-6,y,x+6,y+4);b(B,x-5,y+1,x+5,y+3);
      l(G,x-3,y+1,x+2,y+1);l(U,x+1,y+3,x+4,y+3);
    }
  }
  b(K,66,16,93,24);b(B,68,17,91,23);l(G,68,17,90,17);
  b(K,73,20,86,35);b(I,74,21,85,34);
  for(let y of [23,27,31]){l(K,74,y+2,85,y-2);l(T,74,y+1,85,y-3)}
  b(K,68,34,91,40);b(B,69,35,90,37);l(G,69,35,80,35);
  f(U,70,37,89,37,85,43,74,43);l(G,72,41,86,41);
  // Twinned moth wings under clear red wax.
  o(K,80,51,14,13);o(R,80,51,12,11);o(P,80,51,11,10);o(R,80,51,9,8);
  for(const sign of [-1,1]){
    f(P,80,50,80+8*sign,46,80+6*sign,52,80+4*sign,52,80+6*sign,56,80,53);
    l(F,80+2*sign,50,80+6*sign,48);d(F,80+3*sign,53);
    l(P,80+sign,48,80+3*sign,46);
  }
  l(F,80,48,80,54);l(F,71,47,74,44,79,42);d(F,72,50);
  b(K,63,60,96,65);b(B,64,61,95,63);l(G,64,61,80,61);l(U,66,63,92,63);
  for(let x of [69,91])rivet(a,x,63);
  cel(1,()=>{l(F,82,43,85,44,88,47);d(F,88,49);d(P,89,50)});
  cel(2,()=>{l(W,76,26,80,24);d(W,81,29);d(W,82,28)});
}

const shops=[furnace,retort,dynamo,press].map(draw=>{
  const a=page(10,ramps);doors(a);surround(a);footing(a);draw(a);
  return a.finish();
});
if(proof){
  contact('shops',shops.map(q=>q.image));
}

// The two additions at each works are permanent, so their brass or
// luminous silhouettes remain visible while the selector moves away.
function attachment(n){
  const a=sheet(16,16);
  const {dot:d,rect:b,line:l,oval:o,poly:f}=a;
  switch(n){
  case 0: // Two-part mould on a common hinge.
    for(const x of [1,9]){
      b(1,x,4,x+5,12);b(2,x,3,x+4,10);
      l(3,x,4,x+2,2,x+4,2);l(3,x,4,x,10);
      b(1,x+1,5,x+3,9);b(0,x+2,5,x+3,8);
      d(2,x+2,8);d(3,x+1,9);
    }
    b(2,2,12,13,13);l(3,3,12,6,12);l(3,7,3,7,12);l(1,8,4,8,12);
    break;
  case 1: // The diamond wheel.
    o(1,8,8,6);o(2,8,8,5);o(1,8,8,4);
    for(let i=0;i<12;i++){
      const t=i*Math.PI/6,xy=r=>[8+Math.round(r*Math.cos(t)),8+Math.round(r*Math.sin(t))];
      l(i>5?3:2,...xy(5),...xy(7));
      if(!(i%2))l(2,8,8,...xy(4));
    }
    o(3,8,8,2);o(1,8,8,1);d(3,8,8);
    break;
  case 2: // Paired phials and corks.
    for(const x of [1,9]){
      b(1,x,5,x+5,13);l(2,x,5,x,12,x+1,13,x+4,13,x+5,12,x+5,5);
      b(1,x+1,2,x+4,5);b(2,x+1,2,x+4,3);l(3,x+1,2,x+3,2);
      b(2,x+1,8,x+4,12);l(3,x+1,8,x+3,8);l(3,x+1,5,x+1,7);d(3,x+2,10);
    }
    break;
  case 3: // Cold condenser.
    b(1,3,4,12,12);b(2,7,1,9,14);
    for(let i=0;i<3;i++){
      const y=i*3+5;
      l(1,2,y,4,y+1,12,y-1,13,y);l(2,2,y-1,4,y,12,y-2,13,y-1);l(3,3,y,7,y-1);
    }
    l(2,1,2,3,2,3,4);l(2,12,10,12,13,15,13);d(3,8,1);d(3,14,13);
    break;
  case 4: // Centrifugal governor.
    b(1,6,2,9,14);b(2,7,2,8,14);l(3,7,6,7,11);
    for(let x of [2,13]){
      l(2,7,2,x,7,7,12);o(1,x,7,2);o(2,x,6,2);d(3,x-1,5);d(3,x,5);
    }
    l(3,6,1,9,1);l(2,4,13,11,13);l(1,3,14,12,14);l(3,5,13,7,13);
    break;
  case 5: // A double-jawed scrap press.
    b(1,1,3,14,5);b(2,2,3,13,4);l(3,2,3,10,3);
    b(1,1,12,14,14);b(2,2,12,13,13);
    for(let x of [2,12]){b(1,x,4,x+1,12);l(3,x,5,x,11)}
    b(1,6,1,9,7);b(2,7,1,8,7);l(2,5,1,10,1);b(2,5,7,10,8);l(3,5,7,8,7);
    l(2,4,11,6,10,8,11,10,10,12,11);d(3,7,10);
    break;
  case 6: // Proof die with a seal impressed on its face.
    o(2,8,4,3);o(1,8,4,2);l(3,6,3,8,2);d(3,8,4);
    b(1,6,6,10,10);b(2,6,6,8,9);l(3,6,7,6,8);
    f(2,2,11,5,9,11,9,13,11,13,13,2,13);
    l(3,3,10,7,10);l(1,4,12,11,12);l(2,2,14,13,14);
    break;
  case 7: // Crown stamp.
    f(2,1,4,5,8,8,2,11,8,15,4,13,12,3,12);
    l(3,1,4,4,8,5,8,8,3);l(3,10,7,11,8,14,5);
    for(let x of [1,8,14])o(3,x,x===8?2:4,1);
    l(1,4,10,12,10);b(2,3,12,13,13);l(3,4,12,11,12);d(3,8,8);
    break;
  }
  const x=n%2?136:24;
  const parts=[];
  for(let j=0;j<2;j++)for(let i=0;i<2;i++){
    const data=a.read(8*i,8*j);
    assert(data.some(Boolean));
    parts.push(object(x-8+i*8,28+j*8,data,n===2||n===3?4:7));
  }
  parts.push(object(x-4,67,reagent,3));
  return parts;
}
const fittings=Array.from({length:8},(_,n)=>attachment(n));
// On Hours, the shift dial occupies the last three tiles of the top
// three rows. Move both pairs of upper corners below it, keeping the
// lower corners level and clear of the fitted parts.
const dial=process.argv.includes('--hours');
const sights=[24,136].map(x=>dial?focus(x,39,20,15):focus(x,36,20,19));
if(dial) for(const [y,x] of sights.flat()) assert(x<=136 || y>=40,'socket cursor covers the dial');
if(proof){
  contact('fitted',shops.flatMap((art,i)=>[
    compose(art,[...sights[0],...fittings[i*2]]),compose(art,[...sights[1],...fittings[i*2],...fittings[i*2+1]])
  ]));
}

const block=(art,i)=>art.tiles.slice(16*i,16*i+16);
// A paid batch rises from the working core in its own enamel bezel.
// The device inside is the exact 16px engraving from the goods diagram.
function medallion(ware){
  const [x,y]=centers[ware];
  const a=sheet(24,24),{dot:d,line:l,oval:o}=a;
  o(1,11,11,11);o(2,11,11,10);o(1,11,11,9);
  l(3,3,6,6,3,9,2);l(3,15,20,17,19,19,17);
  for(let j=0;j<16;j++)for(let i=0;i<16;i++){
    const u=x-8+i,v=y-8+j;
    const id=diagram.map[(v>>3)*20+(u>>3)];
    const pixel=decode(block(diagram,id))[(v&7)*8+(u&7)];
    if(pixel && (i-8)**2+(j-8)**2<=64)d(pixel,3+i,3+j);
  }
  // Lift only the object, leaving the sight glass and its lens behind.
  const ink=[4,4,5,6][ware-3];
  return a.tiles().map(({pixels},i)=>object(68+i%3*8,(i/3|0)*8,pixels,ink));
}
const batches=[3,4,5,6].map(medallion);
const stars=[picture(
  '........','........','...1....','..1231..',
  '...2....','........','........','........'),picture(
  '...1....','...2....','..121...','1223221.',
  '..121...','...2....','...1....','........')];
const shower=Array.from({length:10},(_,t)=>{
  const list=[];
  for(const sign of [-1,1])for(let j=0;j<3;j++){
    const k=(t+j+(sign===1?1:0))%4;
    const x=76+sign*(12+3*j+Math.min(t,5));
    const y=57-13*j-3*t;
    list.push(object(x,y,stars[k===0||k===2?0:1],j===1?4:5));
  }
  return list;
});
function receipt(id,step){
  const parts=batches[id].map(([y,...rest])=>[y+44-step*4,...rest]);
  return [...(shower[step]||[]),...parts];
}
if(proof)contact('receipt',shops.flatMap((art,i)=>
  [1,4,7,10].map(step=>compose(art,[...fittings[2*i],...fittings[2*i+1],...receipt(i,step)],(step>>2)&1))
),4);
for(let i=0;i<4;i++)for(let t=0;t<=10;t++)
  compose(shops[i],[...fittings[2*i],...fittings[2*i+1],...receipt(i,t)]);

// An all-locked plate bounds every subset of locks. Test both phases,
// including artwork mounted in both sockets at once in every workshop.
for(const phase of [0,1]){
  for(const list of flows)compose(diagram,[...lockMarks,...list],phase);
  for(const [i,art] of shops.entries())for(const sight of sights)
    compose(art,[...sight,...fittings[2*i],...fittings[2*i+1]],phase);
}

// Allocate the common door tiles first in all four atlases. This lets
// the cartridge upload the two doors from just one pattern strip.

const common=new Map();
for(const [i,id] of shops[0].map.entries()){
  if(i%20>=6 && i%20<14)continue;
  const tile=block(shops[0],id);
  for(const art of shops){
    assert.deepEqual(block(art,art.map[i]),tile);
    assert.equal(art.attributes[i],shops[0].attributes[i]);
  }
  if(!common.has(tile.join()))common.set(tile.join(),common.size);
}

const numbers=(list,row=16)=>list.map((n,i)=>(i%row?' ':'\n    ')+n+',').join('');
let src=`/* Drawn and packed by campaign/art/works.mjs. */
#include <string.h>
#include "house.h"
#include "hal.h"

typedef struct {
    const uint8_t *patterns, *map, *attr;
    const HousePatch *patch;
    uint8_t end, count;
} WorksPlate;
`;
function bytes(name,data,width=16){
  assert(data.every(n=>Number.isInteger(n)&&n>=0&&n<256),name);
  src+='static const uint8_t '+name+'[] = {'+numbers(data,width)+'\n};\n';
}
src+='static const uint16_t colors[] = {'+numbers(diagram.palette,4)+'\n};\n';
src+='static const uint16_t stains[] = {'+numbers(glaze.flat(),4)+'\n};\n';
bytes('doors',[...common.keys()].flatMap(key=>key.split(',').map(Number)));
const plateRows=[];
for(const [n,art] of [diagram,...shops].entries()){
  assert.deepEqual(art.palette,diagram.palette);
  assert.equal(art.rows,10);
  const ids=n?new Map(common):new Map();
  const remap=[],parts=[];
  for(let i=0;i<art.tiles.length/16;i++){
    const tile=block(art,i),key=tile.join();
    if(!ids.has(key)){ids.set(key,ids.size);parts.push(...tile)}
    remap.push(ids.get(key));
  }
  assert(ids.size>128 && ids.size<256 && common.size<128);
  assert(art.attributes.every(p=>p<8));
  const moves=art.patches.map(([m,x,y,b,a])=>[m,x,y,remap[b],remap[a]]);
  assert(moves.length<=24 && new Set(moves.map(([,x,y])=>20*y+x)).size===moves.length);
  bytes('parts'+n,parts);
  bytes('ids'+n,art.map.map(id=>remap[id]),20);
  bytes('inks'+n,art.attributes,20);
  if(moves.length){
    src+='static const HousePatch cels'+n+'[] = {\n'+
      moves.map(row=>'    {'+row.join(',')+'},\n').join('')+'};\n';
  }
  plateRows.push(['parts'+n,'ids'+n,'inks'+n,moves.length?'cels'+n:'0',ids.size,moves.length]);
}
src+='static const WorksPlate charts[] = {\n'+plateRows.map(row=>'    {'+row.join(',')+'},\n').join('')+'};\n';
bytes('items',pool.data.flat());
bytes('locks',lockMarks.flat());
bytes('sights',sights.flat(2));
bytes('fittings',fittings.flat(2));
bytes('routes',flows.flat(2));
bytes('batches',batches.flat(2));
bytes('shower',shower.flat(2));
bytes('sizes',flows.map(row=>row.length));
bytes('starts',flows.map((_,i)=>flows.slice(0,i).reduce((v,row)=>v+row.length,0)));

// Individual 8×8 groups can change colour by swapping their OBJ ramp.
// No global scratch or background writes are needed when focus moves.
src+=`
void works_load(uint8_t view) MINE_BANKED
{
    const WorksPlate *p=charts+view;
    uint8_t start=view ? ${common.size}u : 0u;
    hal_bg_palettes(8u,colors);
    if (start) hal_zoom_bg_pattern(0,0,start,doors);
    hal_zoom_bg_pattern(0,start,128u-start,p->patterns);
    hal_zoom_bg_pattern(0,128u,p->end-128u,p->patterns+(uint16_t)(128u-start)*16u);
    for (uint8_t y=0;y<10u;++y) {
        uint8_t at=y*20u;
        hal_window_row(0,y,20u,p->map+at,p->attr+at);
    }
    house_video.count=p->count;
    if (p->count) memcpy(house_video.patch,p->patch,p->count*sizeof(HousePatch));
    for (uint8_t i=0;i<5u;++i) hal_obj_palette(i+3u,stains+i*4u);
    hal_extra_obj(16u,${pool.data.length}u,items);
}

static uint8_t put_group(uint8_t slot,const uint8_t *obj,uint8_t count,uint8_t phase)
{
    while (count--) {
        uint8_t attr=obj[3];
        if ((attr&7u)==3u) attr+=phase;
        hal_sprite(slot++,obj[1],obj[0],obj[2],attr);
        obj+=4;
    }
    return slot;
}

/* View zero selects a good and bits mark locks in good order. Views
 * one to four select left or right and bits mark permanent fittings.
 * Focus 2 delivers a paid batch. Focus 3 shows the resting workshop. */
void works_mark(uint8_t view,uint8_t focus,uint8_t bits,uint8_t frame) MINE_BANKED
{
    uint8_t slot=5u,phase=(frame>>4)&1u;
    if (!view) {
        for (uint8_t i=0; i<7u; ++i,bits>>=1)
            if (bits&1u) slot=put_group(slot,locks+i*4u,1u,0u);
        slot=put_group(slot,routes+(uint16_t)starts[focus]*4u,sizes[focus],phase);
    } else {
        const uint8_t *set=fittings+(view-1u)*40u;
        if (focus<2u) slot=put_group(slot,sights+focus*16u,4u,0u);
        if (focus==2u) {
            const uint8_t *piece=batches+(view-1u)*36u;
            uint8_t step=frame<40u ? frame>>2 : 10u;
            if (step<10u) slot=put_group(slot,shower+step*24u,6u,0u);
            for (uint8_t i=0;i<9u;++i,piece+=4)
                hal_sprite(slot++,piece[1],piece[0]+44u-step*4u,piece[2],piece[3]);
        }
        if (bits&1u) slot=put_group(slot,set,5u,phase);
        if (bits&2u) slot=put_group(slot,set+20u,5u,phase);
    }
    while (slot<40u) hal_hide_sprite(slot++);
}
`;
save('works.c',src);
console.log('Ward Engine:',common.size,'shared BG tiles,',pool.data.length,'OBJ tiles');
