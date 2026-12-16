// Saint Orra, engraved at LCD scale. The four digits above each 16×16 lot
// choose one ramp per 8×8 quarter. All strokes are made at native resolution.
// Run from mine with node campaign/scenery/city.mjs build/campaign.
import assert from 'node:assert/strict';
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {brass} from '../../house/art/ink.mjs';
import {bgr} from '../mine/press.mjs';

const out=process.argv[2] || 'build/campaign';
const hours=process.argv.includes('--hours');
mkdirSync(out,{recursive:true});
const palette=[
  brass,
  '180f24 41273f 8a5060 e4a273', // claret cobbles
  '160e22 69283f bf5055 ffb66f', // garnet
  '140f25 362b50 71618a eba970', // slate
  '130f23 20334a 38716e a5b672', // moss
  '110f24 1c2850 2b637c 81bcbc', // canal
  '160e21 54293f b26047 ffc870', // rust
  '100d21 1c3846 119779 91ffca', // patent light
];
const rgb=ramps=>ramps.flatMap(p=>p.split(' ').map(bgr));
// On arrival by rail, the carriage still occupies objects 16..55 and
// colours 0 and 3..7. Borrow the latter colours exactly, without changing
// any live ones. Only the cursor and gas lamps use their own ramps.
const train=readFileSync(new URL('../crossing.inc',import.meta.url),'utf8');
const shared=train.match(/passage_palettes\[20\]\s*=\s*\{([^}]+)\}/)[1].match(/\d+/g).map(Number);
assert.equal(shared.length,20);
const sight='000000 191227 6dbbc8 e5fff1',gas='000000 130e23 eb8e36 ffe8ba';
const objSlots=[5,7,2,6,1]; // House, rival, lamp, smoke, sight

// A pen value of zero is the darkest colour on paper or transparent on OBJ.
function sheet(w,h,pen=0) {
  const pixels=new Uint8Array(w*h).fill(pen);
  const dot=(x,y,c)=>{if(x>=0 && x<w && y>=0 && y<h)pixels[y*w+x]=c;};
  function box(x,y,r,b,c){
    for(let j=y;j<=b;j++)for(let i=x;i<=r;i++)dot(i,j,c);
  }
  function stroke(c,x,y,...path){
    while(path.length) {
      const u=path.shift(),v=path.shift(),n=Math.max(Math.abs(u-x),Math.abs(v-y),1);
      for(let i=0;i<=n;i++)dot(x+Math.round((u-x)*i/n),y+Math.round((v-y)*i/n),c);
      x=u;y=v;
    }
  }
  function stamp(x,y,rows) {
    for(let t=0;t<rows.length;t++)for(let j=0;j<rows[t].length;j++) {
      const p=rows[t][j];
      if(p===' ') continue;
      if(!'.0123'.includes(p))throw Error('Unexpected pen '+p);
      dot(x+j,y+t,p==='.'?0:+p);
    }
  }
  function tile(x,y) {
    const data=[];
    for(let j=0;j<8;j++) {
      let a=0,b=0;
      for(let i=0;i<8;i++) {
        const c=pixels[(y+j)*w+x+i];
        a=a*2+(c&1); b=b*2+(c>>1);
      }
      data.push(a,b);
    }
    return data;
  }
  return {w,h,pixels,dot,box,stroke,stamp,tile};
}
const lots=[],gaps=[],junctions=[],objects=[];
function lot(name,ramps,...rows) {
  const s=sheet(16,16);
  if(typeof rows[0]==='function')rows[0](s);
  else {
    assert.equal(rows.length,16,name);
    rows.forEach((r,i)=>assert.equal(r.length,16,`${name} row ${i}: ${r}`));
    s.stamp(0,0,rows);
  }
  assert.equal(ramps.length,4);
  lots.push({name,s,ramps});
}

// The four trades. Each silhouette repeats an element of its socket plate.
// Copper ribs on the cloche and three live arches.
lot('GLASS','0770',
  '.2332.....3.....',
  '..21....12221...',
  '..21...232.221..',
  '..21..23.212.21.',
  '..21..21.212121.',
  '..21.12122121221',
  '.121.2222222222.',
  '.121...1111111..',
  '.22222222222222.',
  '.1.22..22..22.1.',
  '.12..22..22..21.',
  '.1.33..33..33.1.',
  '.1.32..32..32.1.',
  '.1.32..32..32.1.',
  '.22222222222221.',
  '...1111111111...');

// The green cross rests in a gabled dispensary.
lot('PHYSIC','6270',
  '....2.......11..',
  '...232.....232..',
  '..21221...21121.',
  '..22111..211111.',
  '.221111222222221',
  '.11121111211211.',
  '...221..23.32.2.',
  '..2...2.21.11.2.',
  '.21.3.1.2222222.',
  '.2..3...21....2.',
  '.2.333..21.33.2.',
  '.2..3...21.21.2.',
  '.21.2.1.21.21.2.',
  '.222222.21....2.',
  '.111111.2222222.',
  '...111....111...');

// The flywheel and stepped lights of Engine Hall.
lot('ENGINE','3602',
  '...........2332.',
  '..222.......21..',
  '...2....222.21..',
  '...2.....1..21..',
  '...2..2..21.21..',
  '...2121..21.21..',
  '..21.21.21..21..',
  '.21..212111221..',
  '.22222222222222.',
  '.1.2332..1.21.1.',
  '.123.1.2.1.32.1.',
  '.12.2332.1.21.1.',
  '.12.21.2.1....1.',
  '.1.2222..1.22.1.',
  '.22222222222221.',
  '...1111111111...');

// The chancery needles hold the seal in suspension.
lot('SEAL','1177',
  '..3..........3..',
  '..2..........2..',
  '.121........121.',
  '.221........221.',
  '12211..11..12211',
  '.111..2332..111.',
  '.212.211112.212.',
  '.131211..112131.',
  '.112.122221.211.',
  '.221123..321122.',
  '.121.22..22.121.',
  '.121.122221.121.',
  '.2111..22..1112.',
  '.1131.2332.1311.',
  '.1121.2112.1211.',
  '...1111111111...');

// The covered Exchange spans both banks.
lot('EXCHANGE','7700',
  '.......33.......',
  '......2222......',
  '....233..232....',
  '...231.21.212...',
  '33231.1221.21233',
  '2.21.211.21.12.2',
  '2.21.21..21.12.2',
  '2.222222222222.2',
  '1222222222222221',
  '.3.33.3..3.33.3.',
  '32.22.2..2.22.23',
  '.1.11.1..1.11.1.',
  '.2.32.2..2.23.2.',
  '.222222..222222.',
  '.11111.22.11111.',
  '......1221......');

// Council clock tower with bell stairs.
lot('COUNCIL','0360',
  '.....3..........',
  '....22..........',
  '...1211.........',
  '..122111....2...',
  '...2222....232..',
  '..2.3.32..21121.',
  '..233.32.2111112',
  '..23223222222222',
  '..122221.1....1.',
  '..21.212.21..21.',
  '..2..212.3.33.3.',
  '..222222.2.22.2.',
  '..2.32.2.1.11.1.',
  '..2.21.2.2.22.2.',
  '.222..222222222.',
  '...1111111111...');

// The brass arm over the observatory tracks a second moon.
lot('COLLEGE','7700',
  '............31..',
  '..........1233..',
  '.......222332...',
  '.....233221.....',
  '....23122221....',
  '...23.2211121...',
  '...21121..121...',
  '...2222222222...',
  '.23333333333332.',
  '..111111111111..',
  '..32.32.32.32.1.',
  '..21.21.21.21.1.',
  '..21.21.21.21.1.',
  '..21.21.21.21.1.',
  '.23333333333332.',
  '1111111111111111');

// The bank pediment, roundel and columned treasury.
lot('BANK','6600',
  '................',
  '.......33.......',
  '.....332233.....',
  '...332.33.233...',
  '.3321.3223.1233.',
  '32111.3223.11123',
  '2222222332222222',
  '.33333333333332.',
  '..11.11..11.11..',
  '..32.32..32.32..',
  '..21.21..21.21..',
  '..21.21..21.21..',
  '..21.21..21.21..',
  '..22.22..22.22..',
  '.33333333333332.',
  '1111111111111111');

// The Cinder Club mansard and balcony.
lot('CLUB','2200',
  '...22.......22..',
  '...11..22...11..',
  '..223333333322..',
  '..21.11..11.12..',
  '.121231..132121.',
  '.21111111111111.',
  '.22222222222222.',
  '.11.2..22..2.11.',
  '.1.323.33.323.1.',
  '.1.232.22.232.1.',
  '.11.2..11..2.11.',
  '1222222222222221',
  '.13121.22.12131.',
  '.1111.2332.1111.',
  '.2222.2..2.2222.',
  '...1111111111...');

// Canal connections follow the same compass bits as the survey model.
// A bridge carries the tramway east-west over the water, like the Exchange.
const N=1,E=2,S=4,W=8;
function water(a,mask,n) {
  const {w,h,dot}=a;
  const cx=w/2-.5,cy=h/2-.5;
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
    const dx=x-cx,dy=y-cy;
    const sx=(dx<0?mask&W:mask&E)?0:dx;
    const sy=(dy<0?mask&N:mask&S)?0:dy;
    const r=Math.sqrt(Math.min(sx*sx+dy*dy,dx*dx+sy*sy));
    let c=0;
    if(r>=6.2)c=((x-y+n)&3)?1:0;
    else if(r>=5.4)c=((x+y+n)&3)?2:3;
    else if(r>=4.4)c=0;
    else if(r>=3.2)c=1;
    else c=2;
    if(r<4.5) {
      const ripple=(y*59+x*11+n*37)&63;
      if(ripple<16)c=1;
      if(ripple>54)c=2;
      if(ripple<5)c=3;
      if(!((n+y)&3) && ((x+y+n)&7)<=1)c=3;
    }
    dot(x,y,c);
  }
}
for(const [i,mask] of [N|S,E|W,N|E,E|S,S|W,W|N].entries())lot('CANAL'+i,'5555',a=>water(a,mask,i));

// The Well and Station stand on the inner bends beside the Exchange.
// Keep the original canal pixels at the perimeter to meet its alleys.
const shore=[];
if (hours) {
  const well=[
    '    .333.   ',
    '   .33222.  ',
    '  .33332221.',
    '  .11111111.',
    '    .3..2.  ',
    '    .3.12.  ',
    '    .3.12.  ',
    '   .232223. ',
    '  .23333322.',
    '  .33.22.32.',
    '  .32211232.',
    '  .33222222.',
    '  .23132322.',
    '   .122221. ',
  ];
  const terminal=[
    '     .32.     ',
    '    .3221.    ',
    '    .3331.    ',
    '    .3131.    ',
    '   ..2221..   ',
    ' .22222222221.',
    '.333333333333.',
    '.1.31.31.31.1.',
    '.1.21.21.21.1.',
    '.1.32.12.32.1.',
    '.2.32.11.32.2.',
    '.2222.11.2222.',
    '.33322..22333.',
    ' .1111111111. ',
  ];
  for (const [name,mask,variant,x,rows] of [
    ['WELL_E',E|S,3,2,well], ['WELL_W',S|W,4,2,well],
    ['CENTRAL_E',N|E,2,1,terminal], ['CENTRAL_W',W|N,5,1,terminal],
  ]) {
    const s=sheet(16,16);
    water(s,mask,variant);
    s.stamp(x,1,rows);
    shore.push({name,s,ramps:'5555'});
  }
}

function road(a,vertical) {
  const {w,h,dot}=a;
  for(let n=0;n<(vertical?h:w);n++){
    const d=(u,c)=>vertical?dot(u,n,c):dot(n,u,c);
    d(4,0);d(5,2);d(6,1);d(7,(n&3)?1:2);d(8,1);d(9,1);
    d(10,n&3?2:1);d(11,0);
  }
}

for(let i=0;i<2;i++)lot('BRIDGE'+i,'5555',a=>{
  water(a,N|S,i);
  const {box:b,dot:d,stroke:l}=a;
  b(0,4,15,11,0);
  b(0,5,15,5,3);
  b(0,6,15,8,1);
  b(0,10,15,10,2);
  for(let z=2;z<16;z+=4) {
    d(z,7,2); d(z,9,2);d(z,10,3);d(z,11,1);
    if(z===2 || z===14) {b(z-1,3,z,5,0);b(z-1,4,z,4,3);}
  }
  if(i) {
    l(0,0,4,3,2,6,4,10,4,13,2,15,4);
    l(2,0,3,3,1,6,3,9,3,12,1,15,3);
  }
});

// The same streets surround winter parks, marsh light, botanic courts and
// formal avenues. Keep the brightest shade to the upper left of the crown.
function poplar(a,x,y,h) {
  const {box:b,dot:d}=a;
  b(x-2,y,x+3,y,0);
  b(x,y-h,x,y,0);
  for(let j=0;j<h-2;j++){
    const r=j<2?0:j<4||j>=h-4?1:2;
    const v=y-h+j;
    b(x-r-1,v,x+r+1,v,0);
    b(x-r,v,x+r,v,1);
    d(x-r,v,2);if(j&1)d(x,v,2);
    if(j===1||j===3||j===5)d(x-r,v,3);
  }
  d(x-1,y-2,2);
}
function turf(a,n) {
  const {box:b,dot:d}=a;
  b(0,0,a.w-1,a.h-1,1);
  for(let i=0;i<22;i++){
    const x=(i*3+n*5)%a.w,y=(i*7+i*i+n)%a.h;
    b(x,y,x+(i&1),y,i%3?0:2);
    if(!(i%5))d(x-1,y-1,2);
  }
}
for(let i=0;i<4;i++)lot('PARK'+i,'4444',a=>{
  turf(a,i);
  const {dot:d,box:b,stroke:l}=a;
  if(i===0 || i===2){
    l(2,0,12,5,10,8,8,8,4,15,3);l(2,0,13,5,11,10,8,10,5,15,4);
    d(4,11,3); d(9,7,3); d(13,3,3);
    poplar(a,3,9,8); poplar(a,12,15,10);
    if(i===2)poplar(a,7,12,12);
  }else{
    poplar(a,2,11,9);poplar(a,13,10,9);
    b(3,12,12,13,0);b(4,11,11,11,2);b(5,10,10,10,3);
    b(6,7,9,9,0);b(7,6,8,9,2); b(6,5,9,5,3);
    if(i===1) {b(7,3,8,4,2);d(7,2,3);}
    else {b(6,3,9,3,3);b(6,4,9,4,0);d(7,1,2);}
  }
});
for(let i=0;i<4;i++)lot('MARSH'+i,i===2?'4437':'4444',a=>{
  turf(a,i+2);
  const {dot:d,box:b,stroke:l}=a;
  for(let j=0;j<7;j++){
    const x=(j*7+i*3)&15,y=(j*i+j*3+4)&15;
    b(x,y,x+3,y,2);b(x-1,y+1,x+5,y+1,0);
    if(j&1){d(x+2,y-1,2);d(x+3,y-2,2);}
  }
  if(i===2){l(0,0,10,4,8,7,10,10,11,15,10);d(11,11,3);d(10,12,2);}
  if(i===0)poplar(a,13,13,7);
});

// Crowded attic windows, soot, patched roofs and occasional lit rooms.
function roof(a,x,y,w) {
  const {box:b,dot:d}=a;
  b(x-1,y-1,x+w,y+5,0);
  b(x+1,y-1,x+w-2,y-1,2);
  b(x+1,y,x+w-2,y+2,1);b(x,y+3,x+w-1,y+3,1);
  b(x+1,y,x+1,y+1,2);b(x,y+2,x,y+3,2);d(x+1,y-1,3);
  for(let j=x+2;j<x+w-2;j+=4){
    d(j,y+1,2); b(j-1,y+2,j+1,y+2,0);d(j,y+3,2);
  }
  b(x-1,y+4,x+w,y+4,2);
  b(x+w-3,y-3,x+w-2,y-1,0);d(x+w-3,y-3,2);d(x+w-3,y-2,1);
}
function house(a,x,y,w,h,n) {
  const {box:b,dot:d}=a;
  b(x-1,y-1,x+w,y+h+1,0);
  b(x,y,x+w-1,y+h-1,1);b(x,y+1,x,y+h-1,2);
  for(let j=y+1;j<y+h-1;j+=4){
    for(let z=x+2;z<x+w-1;z+=3){
      const lit=(n+j+z*2)%5<3;
      b(z-1,j-1,z,j+1,0);d(z-1,j,lit?3:1);
      d(z-1,j+1,lit?2:1);d(z-1,j+2,2);
    }
  }
  b(x,y+h-1,x+w-2,y+h-1,2);
  roof(a,x,y-5,w);
}

for(let i=0;i<4;i++)lot('TERRACE'+i,['3336','2326','1363','3336'][i],a=>{
  const {box:b,dot:d}=a;
  if(!i || i===2) {
    house(a,0,6,7,7,1);house(a,8,8,8,7,i);
    if(i===2)b(11,13,13,14,0);
  }else if(i===1){
    house(a,1,8,14,7,4);b(7,12,9,14,0);
    b(6,11,10,11,3);d(7,13,1);
  }else {
    house(a,8,6,9,6,i);house(a,0,8,7,8,i);
    b(8,12,15,12,0);b(8,13,15,14,1);
  }
});

// Guild kilns and metal sheds. Vary the number of chimneys and fire level.
for(let i=0;i<4;i++)lot('GUILD'+i,['1326','3336','6136','1236'][i],a=>{
  const {box:b,dot:d,stroke:l}=a;
  for(let k=0;k<(i%3)+1;k++) {
    const x=3+k*4,y=(k+i)%3;
    b(x-1,y,x+1,y+10,0);b(x,y+1,x+1,y+10,1);b(x,y+1,x,y+8,2);
    b(x-1,y,x+2,y,2);d(x-1,y,3);d(x,y+3,1);
  }
  b(0,8,15,14,0);
  for(let x=0;x<16;x+=5) {
    l(1,x,8,x+4,5,x+4,8,x+1,8);
    l(2,x,8,x+4,5);d(x+2,8,1);
    b(x+1,10,x+4,14,1);b(x,9,x+4,9,2);
    b(x+1,11,x+3,13,0);b(x+1,10,x+2,10,2);
    b(x+1,12,x+2,13,(x+i)%3?3:1);
    d(x+1,13,2);
  }
  b(0,14,14,14,2);
});
for(let i=0;i<4;i++)lot('MARKET'+i,i&1?'2366':'3262',a=>{
  const {box:b,dot:d}=a;
  house(a,2,5,12,4,i);
  for(let x=0;x<16;x+=8) {
    const y=7+((x/8+i)&1);
    b(x,y,x+7,y+7,0);
    for(let k=0;k<3;k++) {
      const u=x+1+2*k;
      b(u,y,u+1,y+2,k&1?2:1);
      d(u,y+1,k&1?3:2);d(u,y+3,k&1?2:1);
    }
    b(x+1,y+4,x+1,y+6,2); b(x+6,y+4,x+6,y+6,2);
    b(x+1,y+6,x+6,y+6,2);d(x+3+(i&1),y+5,3);
  }
});
for(let i=0;i<4;i++)lot('WATCH'+i,i&1?'2136':'1316',a=>{
  const {box:b,dot:d,stroke:l}=a;
  const x=i&1?5:10;
  house(a,1,11,14,4,i);
  b(x-4,5,x+4,14,0);b(x-3,6,x+3,13,1); b(x-3,6,x-3,13,2);
  b(x-1,7,x+1,9,0);b(x-1,7,x,8,3);d(x-1,8,2);
  b(x-1,12,x+1,14,0);b(x-3,10,x+2,10,2);
  if(i<2)for(let k=0;k<5;k++)b(x-k,1+k,x+k,1+k,1);
  else for(let u=-3;u<=3;u+=3)b(x+u,3,x+u+1,4,2);
  if(i<2)l(2,x-4,5,x,1,x+2,3);
  b(x-4,5,x+4,5,2);d(x,1,3);d(x,0,1);
});

// Quayside warehouses have shutters, arched sluices, or a jib crane.
function wharf(a,n) {
  const {box:b,dot:d,stroke:l}=a;
  if(n===0 || n===3) {
    house(a,n?7:-1,7,10,7,n);
    const x=n?4:11,dir=n?1:-1;
    l(1,x-2,13,x,2,x+1,13,x+3,13);
    l(2,x-3,13,x,2,x+2,13);
    l(2,x-dir*4,5,x+dir*4,2,x+dir*4,3,x-dir*4,6);
    l(1,x-dir*4,5,x-dir*4,10);d(x-dir*4,11,3);
    b(x-3,12,x+2,13,1);b(x-2,12,x+1,12,2);
  }else {
    house(a,0,5,16,7,n);
    b(0,10,15,13,1);
    for(let x=0;x<15;x+=5){
      b(x+1,11,x+3,13,0);d(x+2,10,0);d(x+2,9,3);
      d(x+2,13,2);d(x+1,14,1);
    }
  }
  b(0,14,15,14,1);
  for(let x=n;x<16;x+=5)b(x,15,x+2,15,2);
}
for(let i=0;i<4;i++)lot('QUAY'+i,['1336','1325','3315','1336'][i],a=>wharf(a,i));

// A half-built hull, resting on scaffolds in the dry dock.
lot('SLIP','1636',
  '....2......3....',
  '....21....221...',
  '....211..2.21...',
  '....2.112..21...',
  '.2..2.....121...',
  '.21.21...1.21.2.',
  '.13222322222132.',
  '..211111111112..',
  '..122222222221..',
  '...2211111122...',
  '.2.1212112121.2.',
  '.2111.2222.1112.',
  '1222222222222221',
  '..2.1......1.2..',
  '1111111111111111',
  '.22111.2211.22..');

// A customs house with glazed attic, lit loading arch and small gable.
lot('BOATHOUSE','3163',
  '.....2..........',
  '....232..11..2..',
  '...23112.21..21.',
  '..2312.122222221',
  '.23123211211111.',
  '231.12.111.22.2.',
  '.122222221.11.1.',
  '..21...21222222.',
  '..2122212111112.',
  '.121...121.2.21.',
  '.12.313.21.3.21.',
  '.12.212.2111111.',
  '.12.111.2222222.',
  '1111111111111111',
  '22.222..222.1222',
  '...11..1..1.1...');

function boulevard(a,n,vertical,quay) {
  const {dot:d,box:b,stroke:l}=a;
  if(vertical) {
    house(a,-1,5,5,11,n);house(a,11,5,5,11,(n+2)%5);
    b(3,1,3,14,1);b(11,0,11,15,0);
  }else {
    house(a,0,1,7,4,n);house(a,8,1,8,4,n+1);
    if(quay) {
      b(0,12,15,13,1);
      for(let x=1;x<16;x+=5){
        b(x,12,x+2,14,0);d(x+1,11,0);d(x,14,2);
      }
      b(0,15,15,15,2);
    }else {
      roof(a,-1,12,8);roof(a,8,12,8);
    }
  }
  road(a,vertical);
  if(n&1) {
    const x=vertical?3:12,y=vertical?12:8;
    b(x,y-3,x,y+1,0);b(x-1,y-3,x+1,y-2,0);
    d(x,y-3,2);d(x,y-2,3);
  }
  if(n===2) {
    const x=vertical?8:3;
    b(x-1,5,x,7,0);d(x,5,3);d(x-2,8,0);d(x+1,8,0);
  }
  if(n===3 && !vertical)l(0,0,0,4,2,9,2,15,0);
}
for(const orientation of ['EAST','NORTH','PORT']) {
  for(let i=0;i<4;i++){
    const ramp=orientation==='NORTH'?'1313':'1133';
    lot(orientation+i,ramp,a=>boulevard(a,i,orientation==='NORTH',orientation==='PORT'));
  }
}

// The central avenue shifts sideways as the two banks grow. All three
// kinds of crossing have to keep the avenue continuous through the turn.
for(const [name,bits] of [['NTURN',N],['STURN',S],['SQUARE',N|S]]){
  lot(name,bits===N?'1133':bits===S?'1113':'1313',a=>{
    boulevard(a,0,false,false);
    const side=sheet(16,16);
    boulevard(side,0,true,false);
    for(let y=0;y<16;y++){
      if((y<6 && (bits&N)) || (y>9 && (bits&S))) {
        for(let x=0;x<16;x++)a.dot(x,y,side.pixels[y*16+x]);
      }
    }
    for(let x=4;x<12;x++) {
      if(bits&N)a.dot(x,5,x===5||x===10?2:1);
      if(bits&S)a.dot(x,10,x===5||x===10?2:1);
    }
    for(let y=6;y<=9;y++) {
      a.dot(5,y,y&1?2:1); a.dot(10,y,y&1?1:2);
    }
    lamps(a,2,9);
  });
}
lot('WATERFRONT','1313',a=>{
  boulevard(a,1,true,true);
  a.box(12,0,15,15,1);
  for(let y=0;y<16;y+=4){
    a.box(12,y,15,y,0);a.box(12,y+1,15,y+1,2);a.dot(13,y+1,3);
  }
});

// Between the lots are alleys and shared corners. A boundary is engraved
// once on the street separating two interests, never on both properties.
function gap(name,v,ramps,draw) {
  const s=v?sheet(16,8):sheet(8,16);
  draw(s);
  gaps.push({name:(v?'NS_':'EW_')+name,s,ramps});
}
function paving(a,n) {
  const {w,h,dot:d,box:b}=a;
  b(0,0,w-1,h-1,1);
  for(let y=(n&1);y<h;y+=2)for(let x=((y>>1)+n)%3;x<w;x+=4) {
    if((x+y+n)%7===1)d(x,y,2);
    if((x*3+y+n)%5<2)b(x,y-1,x+1,y-1,0);
  }
}
function lamps(a,x,y) {
  const {dot:d,box:b}=a;
  b(x,y-6,x,y,0); b(x-1,y-5,x+1,y-3,0);
  d(x,y-4,3);d(x,y-5,2);d(x+1,y-4,2);
  b(x-1,y+1,x+1,y+1,1); d(x+1,y,2);
}
for(const v of [false,true]){
  gap('YARD',v,'13',a=>{
    paving(a,0);
    if(v){
      a.box(0,0,15,0,0);a.box(1,1,12,1,1);
      a.box(0,2,15,2,2);a.box(0,6,15,7,0);
      a.box(5,5,7,7,1);a.dot(5,5,2);
    }else {
      a.box(0,0,0,15,2);a.box(1,0,1,15,0);a.box(7,0,7,15,0);
      for(let y=2;y<15;y+=4)a.dot(0,y,0);
    }
  });
  gap('TREE',v,'44',a=>{
    turf(a,1);
    if(v){poplar(a,4,7,7); poplar(a,11,6,6);}
    else {poplar(a,4,9,8);poplar(a,2,15,7);}
  });
  gap('LAMP',v,'61',a=>{
    paving(a,2);
    lamps(a,v?4:3,7);
    if(v){a.box(0,0,15,0,0);a.box(0,1,15,1,1);a.dot(4,2,2);}
    else {a.box(0,0,0,15,0);a.box(7,0,7,15,0);a.box(2,13,4,13,2);}
  });
  gap('LOFT',v,v?'33':'36',a=>{
    if(v){roof(a,1,3,15);a.box(0,0,15,0,0);}
    else {house(a,0,6,8,8,4);a.box(0,14,7,15,1);}
  });
  gap('PARK',v,'44',a=>turf(a,v?2:1));
  gap('QUAY',v,'35',a=>{
    paving(a,0);
    if(v){
      a.box(0,1,15,1,0);a.box(0,2,15,2,2);
      a.box(0,6,15,6,0);a.box(0,5,15,5,2);
      for(let x=1;x<16;x+=4){a.dot(x,5,1);a.dot(x,1,1);}
    }else {
      a.box(0,0,0,15,0);a.box(2,0,2,15,2);a.box(7,0,7,15,0);
      for(let y=2;y<16;y+=4){a.box(0,y,4,y,0);a.dot(2,y,3);}
    }
  });
  gap('ROAD',v,'13',a=>{
    if(v){house(a,-2,0,6,7,2);house(a,12,0,5,9,0);}
    else {house(a,-1,1,9,4,3);roof(a,-1,12,9);}
    road(a,v);
  });
  gap('RIVER',v,'55',a=>water(a,v?N|S:E|W,v?1:3));
  // A gated avenue or a weir carries the survey line over its respective
  // thoroughfare. In particular, House bridges have four complete edges.
  for(const type of ['BORDER','GATE','WEIR'])for(let k=0;k<2;k++)gap(type+k,v,'77',a=>{
    const {dot:d}=a;
    if(type==='GATE')road(a,v);
    if(type==='WEIR'){
      water(a,v?N|S:E|W,1);
      for(let n=0;n<a.pixels.length;n++)if(a.pixels[n]===3)a.pixels[n]=2;
    }
    for(let i=0;i<16;i++){
      const draw=(j,c)=>v?d(i,j,c):d(j,i,c);
      if(type==='BORDER'){
        draw(k?6:1,1);
        if(!(i&3))draw(k?7:0,2);
      }else{
        draw(2,0);draw(5,0);
      }
      draw(3,k?2:3);draw(4,k?3:2);
      if(i===6 || i===9){
        draw(3,3);draw(4,3); draw(2,2);draw(5,2);
      }
    }
  });
}
function cross(name,ramps,draw){
  const s=sheet(8,8);
  draw(s);
  junctions.push({name,s,ramps});
}
for(let i=0;i<4;i++)cross('LANE'+i,['1','3','1','6'][i],a=>{
  paving(a,i);
  if(i===1)roof(a,0,2,8);
  if(i===2){
    a.box(0,3,7,6,0);a.box(0,4,7,5,1);a.dot(5,4,2);
  }
  if(i===3)lamps(a,4,6);
});
cross('TREE','4',a=>{turf(a,0);poplar(a,3,7,7);});
cross('POND','4',a=>turf(a,3));
cross('LIGHT','7',a=>{paving(a,2);lamps(a,3,7);});

// Neighbourhood stitching. Bits name the four properties meeting here,
// starting north-west and proceeding clockwise around the crossroads.
// Two diagonal possessions must keep their own separate corners.
for(let m=0;m<16;m++)cross('JOIN'+m,'7',a=>{
  const {dot:d,box:b}=a;
  if(!m || m===15)return;
  const pos=[0,1,2,3].filter(i=>m&(1<<i));
  if(pos.length===2 && (m===3 || m===12)){
    b(0,3,7,3,m===3?3:2);b(0,4,7,4,m===3?2:3);
  }else if(pos.length===2 && (m===6 || m===9)){
    b(3,0,3,7,m===9?3:2);b(4,0,4,7,m===9?2:3);
  }else{
    const inside=pos.length===3;
    if(inside)pos.splice(0,3,6-pos.reduce((a,v)=>a+v));
    for(const i of pos){
      const put=(x,y,c)=>d(i===1||i===2?7-x:x,i>=2?7-y:y,c);
      const stroke=(x,y,c)=>{put(x,y,c);put(y,x,c);};
      const lit=inside?2:3,shade=inside?3:2;
      stroke(3,0,lit);stroke(3,1,lit);put(2,2,lit);
      stroke(4,0,shade);stroke(4,1,shade);stroke(3,2,shade);
      if(!inside)stroke(1,0,1);
    }
  }
});

// One optional 8×8 object above each lot and four cursor corners.
// The first two exterior pixels are transparent on all four corners,
// so the cursor fits the outermost property without touching its caption.
function sprite(name,palette,...rows){
  assert.equal(rows.length,8);
  assert(rows.every(r=>r.length===8));
  const s=sheet(8,8);
  s.stamp(0,0,rows);
  objects.push({name,s,ramps:String(palette-3)});
}
for(let i=0;i<2;i++)sprite('SIGHT'+i,7,
 '........',
 '........',
 i?'..33333.':'..3333..',
 '..31111.',
 '..31....',
 '..31....',
 i?'..31....':'...1....',
 '........');
sprite('FLAG0',3,
 '..11....',
 '.132111.',
 '.1333321',
 '.132221.',
 '.13111..',
 '.121....',
 '.121....',
 '..1.....');
sprite('FLAG1',3,
 '....111.',
 '..113321',
 '.1333221',
 '.132211.',
 '.1311...',
 '.121....',
 '.121....',
 '..1.....');
sprite('SERVICE0',3,
 '...1....',
 '..131...',
 '..131...',
 '.12321..',
 '1333331.',
 '.12321..',
 '..131...',
 '...1....');
sprite('SERVICE1',3,
 '...1....',
 '.11311..',
 '.12321..',
 '1333331.',
 '.12321..',
 '.11311..',
 '...1....',
 '........');
sprite('PAUSED',4,
 '........',
 '.111111.',
 '.131131.',
 '.123321.',
 '.123321.',
 '.131131.',
 '.111111.',
 '........');
sprite('BID',4,
 '........',
 '...1....',
 '..131...',
 '.13221..',
 '1221321.',
 '.12221..',
 '..121...',
 '...1....');
sprite('SEAL',5,
 '..1.....',
 '.131....',
 '113111..',
 '1322321.',
 '.12211..',
 '..121...',
 '..1.....',
 '........');
sprite('HAZE0',6,
 '.11.....',
 '..211...',
 '...121..',
 '....2...',
 '...11...',
 '..12....',
 '...1....',
 '........');
sprite('HAZE1',6,
 '...1....',
 '...12...',
 '..12....',
 '...11...',
 '....2...',
 '...12...',
 '...1....',
 '........');
sprite('COAT0',5,
 '...11...',
 '..1111..',
 '...23...',
 '..111...',
 '..1211..',
 '..111...',
 '..1.1...',
 '..1..1..');
sprite('COAT1',5,
 '...11...',
 '..1111..',
 '...23...',
 '...11...',
 '..121...',
 '..111...',
 '...11...',
 '...1....');
sprite('GLINT0',7,
 '........',
 '........',
 '........',
 '..23....',
 '.....2..',
 '...22...',
 '........',
 '........');
sprite('GLINT1',7,
 '........',
 '....2...',
 '.2......',
 '...23...',
 '...2....',
 '........',
 '........',
 '........');
sprite('BARGE',5,
 '...1....',
 '..121...',
 '..131...',
 '.12221..',
 '.12121..',
 '.12221..',
 '..111...',
 '...1....');
sprite('TRAM',4,
 '...11...',
 '..1..1..',
 '.111111.',
 '12222221',
 '13131321',
 '12222223',
 '.111111.',
 '..1..1..');
// The five-point brazen star belongs to a civic neighbour. A service
// in one of our own blocks always has the four-point green light.
const privilege=[
 '..131...',
 '..131...',
 '.12321..',
 '3333333.',
 '1233321.',
 '.23232..',
 '.32123..',
 '121.121.'];
sprite('PRIVILEGE',5,...privilege);

// Amber map tacks. The destination has a cut glass head. They borrow a
// roof's ornament slot, preserving the number of objects on each row.
for(let i=0;i<2;i++){
  sprite('TACK'+i,5,
    '..1111..',i?'.123321.':'.132221.',
    '.123221.','.122211.',
    '..1111..','...31...','...21...','...1....');
  sprite('FINIAL'+i,5,
    '...11...','..1331..',i?'.132231.':'.132321.',
    '13311331','.122231.','..1331..',
    '...21...','...1....');
}

// The citywide view replaces all the large patterns. Coloured cartouche
// signs stay readable when the House has enclosed several wards at once.
const symbols=[];
function sign(name,pen,...rows){
  const a=sheet(8,8);
  if(typeof rows[0]==='function')rows[0](a);
  else {
    assert.equal(rows.length,8,name);
    assert(rows.every(r=>r.length===8));
    a.stamp(0,0,rows);
  }
  symbols.push({name,s:a,ramps:String(pen)});
}
sign('WORKS',6,
  '........','..32....','..21..2.','..21211.',
  '.232232.','.213312.','.222222.','........');
sign('CIVIC',0,
  '........','...33...','..3223..','.333333.',
  '..2112..','..2112..','.222222.','........');
sign('MART',0,
  '........','...23...','..3222..','.211112.',
  '.323232.','.211112.','.22222..','........');
sign('PRIVILEGE',0,...privilege);
// Brass survey chain. Draw the short tangent to each neighbouring
// title. A diamond of light closes the final link.
for(let mask=0;mask<16;mask++)sign('ROUTE'+mask,0,a=>{
  const {box:b}=a;
  if(mask&N)b(3,0,4,3,2);
  if(mask&E)b(4,3,7,4,2);
  if(mask&S)b(3,4,4,7,2);
  if(mask&W)b(0,3,3,4,2);
  b(2,2,5,5,1);b(3,2,4,5,2);b(2,3,5,4,2);
  b(3,3,4,4,3);
});
sign('GOAL',0,
  '...22...', '..2332..', '.231132.', '23133132',
  '23133132', '.231132.', '..2332..', '...22...');
sign('CANAL',5,
  '1.2112.1','1.2222.1','1.2321.1','1.1221.1',
  '1.2212.1','1.2222.1','1.1322.1','1.2212.1');
sign('BRIDGE',5,
  '1.2112.1','1.2222.1','........','33333333',
  '11111111','22222222','........','1.2212.1');
sign('BID',2,
  '11111111','11.3..11','1.232..1','1.3223.1',
  '1.2222.1','11.22.11','11....11','11111111');
sign('MARSH',4,
  '........','..1...1.','.12..11.','...1....',
  '....21..','.1...1..','..21....','........');
sign('BOWER',4,
  '11111111','11...111','11.21.11','1.222.11',
  '1..21.11','11.2..11','11...111','11111111');
sign('COURT',3,
  '11111111','1..1...1','1.2122.1','11...1.1',
  '1.12.2.1','1.22...1','1....111','11111111');
sign('QUAY',5,
  '11111111','1..11..1','1.22.2.1','1..1.1.1',
  '1.2222.1','1......1','122.2211','11111111');
for(let mask=0;mask<16;mask++)sign('ROAD'+mask,3,a=>{
  const {box:b,dot:d}=a;
  b(0,0,7,7,1);
  for(let y=1;y<7;y+=5)for(let x=1;x<7;x+=5)d(x,y,0);
  if(mask&N)b(3,0,4,4,2);
  if(mask&E)b(3,3,7,4,2);
  if(mask&S)b(3,3,4,7,2);
  if(mask&W)b(0,3,4,4,2);
});
for(let n=0;n<6;n++)sign('BEND'+n,5,a=>{
  const bits=[N|S,E|W,N|E,E|S,S|W,W|N][n];
  for(let i=0;i<8;i++)for(let j=0;j<8;j++){
    const x=i-3.5,y=j-3.5;
    const rx=(x<0?bits&W:bits&E)?0:x;
    const ry=(y<0?bits&N:bits&S)?0:y;
    const r=Math.min(rx*rx+y*y,x*x+ry*ry);
    a.dot(i,j,r<4?2:r<9?0:1);
  }
  a.dot(3,3,3);a.dot(4,4,1);
});
// The outline is expressed on every property edge lacking a House neighbour.
for(const kind of ['HELD','BASE','SERVICE','STALLED'])for(let mask=0;mask<16;mask++)
  sign(kind+mask,kind==='STALLED'?2:7,a=>{
    const {box:b,dot:d,stamp:s}=a;
    b(0,0,7,7,1);
    if(kind==='HELD')s(2,2,['..2.','.2.2','2.2.','.2..']);
    if(kind==='BASE')s(2,2,['3.2.','3232','3333','3.33']);
    if(kind==='SERVICE')s(1,1,['..22..','..33..','233332','233332','..33..','..22..']);
    if(kind==='STALLED')s(1,1,['......','.3..3.','..33..','..33..','.3..3.','......']);
    if(mask&N)b(0,0,7,0,3);
    if(mask&E)b(7,0,7,7,3);
    if(mask&S)b(0,7,7,7,3);
    if(mask&W)b(0,0,0,7,3);
    if(mask===15 && kind==='HELD')d(3,3,3);
  });

// A roof and ring for the Well, and a clock and platforms for the station.
// Reuse each bend at the edge of the symbol so the river stays legible.
if (hours) {
  const well=[' ..33.. ', ' .3332. ', ' ..23.. ', ' .3223. ', ' .3113. ', ' .2222. '];
  const station=['  .23.  ', '  .32.  ', ' .3333. ', ' .2121. ', ' .2121. ', ' .3333. '];
  for (const [name,bend,rows] of [
    ['WELL_E',3,well], ['WELL_W',4,well],
    ['CENTRAL_E',2,station], ['CENTRAL_W',5,station],
  ]) {
    const under=symbols.find(s=>s.name==='BEND'+bend).s.pixels;
    sign(name,5,a=>{
      a.pixels.set(under);
      a.stamp(0,1,rows);
    });
  }
  const bank=['..2332..','.233332.','.111111.','.231132.',
              '.231132.','.231132.','.233332.','........'];
  const club=['........','..23.3..','..3333..','.322223.',
              '.233332.','..2332..','...33...','..2332..'];
  sign('BANK',6,...bank);
  sign('BANK_LIT',7,...bank);
  sign('CLUB',2,...club);
  sign('CLUB_LIT',7,...club);
  sign('BLANK',0,()=>{});
}

const small={
  '1':'26227','2':'61747','3':'61616','4':'55711','5':'74616',
  '6':'34752','7':'71222','8':'25252','9':'25716','0':'25552',
  A:'25755',B:'65656',C:'34443',D:'65556',E:'74647',F:'74644',G:'34553',
  H:'55755',I:'72227',J:'11152',K:'55655',L:'44447',M:'57755',N:'57775',
  O:'25552',P:'65644',Q:'25573',R:'65655',S:'34216',T:'72222',U:'55557',
  V:'55552',W:'55775',X:'55255',Y:'55222',Z:'71247',' ':'00000','+':'02720'
};
function lettering(a,x,y,str,c,tight=false) {
  for(const ch of str) {
    assert(small[ch],ch);
    if(tight && ch==='I'){
      a.box(x,y,x,y+4,c);x+=2;
      continue;
    }
    for(let j=0;j<5;j++)for(let i=0;i<3;i++)
      if(small[ch][j]&(4>>i))a.dot(x+i,y+j,c);
    x+=4;
  }
}
function legend(){
  const a=sheet(160,112);
  const {dot:d,box:b}=a;
  const ramps=new Uint8Array(280);
  const pin=(x,y,name)=>{
    const sign=symbols.find(item=>item.name===name);
    ramps[x+20*y]=+sign.ramps;
    for(let u=0;u<8;u++)for(let v=0;v<8;v++)
      d(x*8+u,y*8+v,sign.s.pixels[u+v*8]);
  };
  // Row letters and column numbers identify the exact title-book address.
  for(let i=1;i<=13;i++){
    if(i<10)lettering(a,i*8+2,1,String(i),i===7?3:2);
    else {
      const x=i*8,c=i&1?3:2;
      b(x+1,1,x+1,5,c);d(x,2,c);
      lettering(a,x+3,1,String(i-10),c);
    }
    b(i*8,6,i*8+6,6,1);
    d(i*8+3,97,i===7?3:1);
  }
  for(let j=1;j<=11;j++){
    lettering(a,2,j*8+1,'ABCDEFGHIJK'[j-1],j===6?3:2);
    d(114,j*8+3,1);
  }
  b(6,7,113,7,2);b(6,96,113,96,2);b(7,7,7,96,2);b(112,7,112,96,2);
  b(117,0,117,111,1);
  for(const y of [6,96])for(const x of [6,113]){
    d(x,y,3);d(x+1,y,2);d(x-1,y,2);d(x,y-1,2);d(x,y+1,2);
  }
  if (!hours) {
    lettering(a,123,2,'ST ORRA',2);
    b(122,9,156,9,1);d(139,9,3);
  } else {
    lettering(a,122,6,'ST',2);
    lettering(a,119,14,'ORRA',3);
  }
  for(const [row,icon,word] of [[2,'HELD15','HOUSE'],[3,'SERVICE15','SERVICE'],
      [4,'STALLED15','STALLED'],[5,'BID','BID'],[7,'WORKS','WORKS'],
      [8,'CIVIC','CIVIC'],[9,'MART','MARKET'],[10,'PRIVILEGE','PRIVILEGE'],
      [12,'CANAL','CANAL'],[13,'ROAD10','ROAD']]){
    const y=hours && row<6 ? row+1 : row;
    pin(15,y,icon);
    const tight=word.length>7;
    lettering(a,tight?128:130,y*8+1,word,3,tight);
  }
  if (hours) {
    pin(15,11,'WELL_E');
    lettering(a,130,89,'WELL',3);
    const icon=symbols.find(s=>s.name==='CENTRAL_E').s;
    for (let y=1;y<7;y++)for (let x=1;x<7;x++) {
      const pen=icon.pixels[x+y*8];
      if (pen) d(67+x,97+y,pen);
    }
    lettering(a,78,98,'STATION',3);
    b(122,55,156,55,1);
  } else for(const y of [51,91])b(122,y,156,y,1);
  // A production key doubles as the four ward colours. The product
  // and sign remain visible even if the entire district belongs to you.
  for(const [col,ramp,word] of [[0,6,'GLASS'],[4,4,'TONIC'],[8,3,'COIL'],[11,2,'SEAL']]){
    const x=col*8;
    pin(col,13,'COURT');
    ramps[col+260]=ramp;
    lettering(a,x+9,105,word,2);
  }
  return {s:a,ramps};
}

// Each view owns BG bank zero and bytes 0..86 of bank one. The shutter
// moth and the four instrument lines beneath the viewport remain resident.
function pool() {
  const archive=new Map(), tiles=[];
  function add(s,x,y,ink) {
    const t=s.tile(x,y),key=t.join(',');
    if(!archive.has(key)){
      archive.set(key,tiles.length/16);
      tiles.push(...t);
    }
    const index=archive.get(key);
    assert(index<(hours?334:343) && ink>=0 && ink<8);
    return [index&255,(index>=256?8:0)|ink];
  }
  return {add,tiles};
}
const large=pool(),smallView=pool();
const header=['/* Generated by campaign/scenery/city.mjs */'];
function index(prefix,list,bank) {
  const width=list[0].ramps.length;
  header.push('enum { '+list.map(m=>prefix+'_'+m.name).join(', ')+' };');
  header.push(`static const uint8_t ${prefix.toLowerCase()}_ink[][${2*width}]={`);
  for(const {name,s,ramps} of list){
    const map=[],attrs=[];
    assert.equal(width*64,s.w*s.h);
    for(let y=0;y<s.h;y+=8)for(let x=0;x<s.w;x+=8){
      const [id,attr]=bank.add(s,x,y,+ramps[map.length]);
      map.push(id); attrs.push(attr);
    }
    header.push('    {'+[...map,...attrs].join(',')+'}, /* '+name+' */');
  }
  header.push('};');
}
index('LOT',lots,large);
index('LANE',gaps,large);
index('CROSS',junctions,large);
if (hours) index('SHORE',shore,large);
index('PLAN',symbols,smallView);
// Keep 63 free: in ward three it would alias the unsurveyed value $FF.
assert(lots.length<=63 && objects.length<=48);
assert.equal(objects[0].name,'SIGHT0');
header.push('enum { '+objects.map((m,i)=>'PLATE_'+m.name+(i===0?'=64':'')).join(', ')+' };');
header.push('static const uint8_t plate_palette[]={'+objects.map(m=>objSlots[m.ramps]).join(',')+'};');

const frame=legend();
const map=[];
for(let y=0;y<14;y++){
  const ids=[],attrs=[];
  for(let x=0;x<20;x++){
    const [id,attr]=smallView.add(frame.s,8*x,8*y,frame.ramps[y*20+x]);
    ids.push(id);attrs.push(attr);
  }
  map.push(...ids,...attrs);
}
const code=['/* Generated by campaign/scenery/city.mjs */',
  '#include "album.h"','#include "cityscape.h"','#include "hal.h"','#include <string.h>'];
function bytes(type,name,data,n=16) {
  code.push('static const uint'+type+'_t '+name+'[]={');
  for(let i=0;i<data.length;i+=n)code.push('    '+data.slice(i,i+n).join(',')+',');
  code.push('};');
}
bytes(16,'inks',rgb(palette),4);
bytes(16,'accents',[...rgb([sight,gas]),...shared],4);
bytes(8,'marks',objects.flatMap(({s})=>s.tile(0,0)));
bytes(8,'lots',large.tiles);
bytes(8,'signs',smallView.tiles);
bytes(8,'frame',map,20);
function upload(name,tiles){
  const n=tiles.length/16;
  for(let i=0;i<n;i+=128)
    code.push(`        hal_zoom_bg_pattern(${i>>8},${i&255},${Math.min(n-i,128)},${name}+${i*16}u);`);
}
code.push('void cityscape_load(uint8_t plan) MINE_BANKED','{',
  '    hal_bg_palettes(8,inks);',
  '    uint8_t count=U.in_transit ? 2u : 7u;',
  '    for(uint8_t i=0;i<count;++i) hal_obj_palette(1u+i,accents+4u*i);',
  '    hal_extra_obj(64u,'+objects.length+'u,marks);',
  '    if (plan) {');
upload('signs',smallView.tiles);
code.push('        memcpy(U.line,frame,sizeof frame);','    } else {');
upload('lots',large.tiles);
code.push('    }','}');
writeFileSync(join(out,'cityplates.h'),header.join('\n')+'\n');
writeFileSync(join(out,'cityplates.c'),code.join('\n')+'\n');
console.log('Saint Orra:',lots.length,'lot plates,',large.tiles.length/16,'street tiles,',
            smallView.tiles.length/16,'plan tiles,',objects.length,'object tiles');
