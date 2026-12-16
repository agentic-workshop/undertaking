// Produce editable indexed pixel art from the original Undertaking studies.
// This is an authoring step. Shipping builds only parse the reviewed digits.
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {resolve,join} from 'node:path';
import {load,png} from './png.mjs';
import {rgb,bgr} from '../../../../mine/campaign/mine/press.mjs';

const here = fileURLToPath(new URL('.', import.meta.url));
const out = resolve(process.argv[2] || join(here,'../../../../mine/campaign/menu/bestiary'));
const paper='100820', tile=8, width=48;
const names=['Fungus','Vine','Ooze','Bell mite','Flintback','Giant fungus','Giant ooze'];
const dims = {
  Reliquary:[[14,9,433,435],[485,8,840,435],[892,113,1323,392],[1340,6,1763,435],
             [12,455,423,861],[447,443,880,868],[889,448,1329,879]],
  Chasm:[[18,10,424,427],[472,11,835,432],[902,19,1307,432],[1335,5,1766,433],
         [8,448,427,862],[448,447,883,870],[898,452,1324,875]]
};
// Local pigments. A mask can share an icy highlight with its tears. Keep
// the inside of every aperture the colour of the menu vellum in shadow.
const bone='582d47 bd7964 ffe6ae', pearl='493352 a78b8b fff0c7';
const iron='3a244b 866080 e6a691', aurum='552541 c5654c ffd581';
const tide='21345b 1f869a 6bf3d1', salt='263557 61829f e7fff3';
const ink='452141 93334e f47658';
const ramps=[
  ['59163a b73758 ff9e67',bone,'461e39 975871 fdd08a','503044 e89578 38fdac'],
  ['124248 249477 abffbb',bone,pearl,'174248 588173 ffbb5b'],
  [pearl,'284463 31a68f 73ffbd',salt,'21435e 9c9c9c 35ffb1'],
  [aurum,iron,'792f40 e98548 ffe49b','2f3948 099989 7cffab'],
  ['382344 795479 b28aab',bone,pearl,'362043 895378 ffd274'],
  ['6b1439 cc204e ff8356',bone,ink,'5e123c bf2553 ffcc8b'],
  [pearl,'163c59 128993 43ffbd',salt,'12435c cbb2a4 2dffa8']
];
const alternate=[
  ['741539 cc344c ff9e61',bone,'492544 aa5f7d fdd084','443344 ffd082 4bffaa'],
  ['1c4e49 2a997d beffad',bone,'571f3d b52c4d ff985c','452042 92506a f6ad70'],
  [pearl,'153e59 1e987d 5bffac','3c315b 8c79a1 f9dfbd','104b50 cebaad 42ff9e'],
  [aurum,iron,'6c373e e0884c ffe6ac','154343 1faa85 8dff9c'],
  ['402049 815a7d d49daf',bone,'482344 9276a1 ffe5b7','4d2146 ba5941 ffad51'],
  ['6b1136 d63250 ffa366',bone,ink,'402040 884469 f6c58f'],
  [pearl,'1e395a 22908d 4effb5','2e2757 70739b d3d0da','213458 d9ced1 29ff96']
];

const triplet=word=>[0,5,10].map(s=>{const v=(word>>s)&31;return (v<<3)|(v>>2)});
const luma=([r,g,b])=>.26*r+.57*g+.17*b;
const distance=(a,b)=>{
  const r=a[0]-b[0],g=a[1]-b[1],v=a[2]-b[2];
  return .28*r*r+.48*g*g+.24*v*v+.32*(r-g)**2+.20*(v-g)**2;
};
const bg=triplet(bgr(paper));
// Centre-weighted area sampling with a bias for narrow illuminated ridges.
// Transparent edges stay hard. No dithering at the native 48px scale.
function sample(src,crop,x,y,w,h) {
  const [l,t,r,b]=crop;
  const px=(r-l)/w, py=(b-t)/h;
  const cx=l+(x+.5)*px, cy=t+(y+.5)*py;
  const values=[0,0,0];
  let total=0,front=0,peak=0,brightest;
  for(let j=Math.floor(cy-py*.52);j<=cy+py*.52;j++) {
    for(let i=Math.floor(cx-px*.52);i<=cx+px*.52;i++) {
      const wt=Math.max(.08,1-2.8*(((i-cx)/px)**2+((j-cy)/py)**2));
      total+=wt;
      const c=src.rgb(i,j);
      let lum=luma(c);
      if(lum<17 && c[0]<36 && c[1]<25 && c[2]<45)continue;
      front+=wt;
      if(lum>peak){peak=lum;brightest=c;}
      for(let k=0;k<3;k++)values[k]+=wt*c[k];
    }
  }
  const alpha=front/total;
  if(alpha<.125 || (alpha<.32 && peak<80))return bg;
  const mean=values.map(v=>v/front);
  const shade=Math.min(1,alpha/.75)**.65;
  const gain=Math.min(1.8,.975+25/(luma(mean)+16));
  return mean.map((v,i)=>Math.min(255,Math.max(0,(v*.82+brightest[i]*.18)*gain*shade)));
}

function design(src,direction,kind) {
  const bounds=dims[direction][kind];
  const set=direction==='Chasm'?alternate:ramps;
  const palettes=set[kind].map(row=>[paper,...row.split(' ')]);
  const decoded=palettes.map(group=>group.map(hex=>triplet(bgr(hex))));
  const cells=[], image=[], grid=Array.from({length:width},()=>Array(width).fill(0));
  const w=kind===1?42:46, h=kind===2 && direction==='Reliquary'?32:46;
  for(let y=0;y<width;y++) {
    const dy=y-(width-h)/2;
    image.push(Array.from({length:width},(_,x)=>{
      const dx=x-(width-w)/2;
      return dx<0||dy<0||dx>=w||dy>=h?bg:sample(src,bounds,dx,dy,w,h);
    }));
  }
  for(let top=0;top<width;top+=tile) {
    const line=[];
    for(let left=0;left<width;left+=tile) {
      const options=decoded.map((pal,index)=>{
        let cost=0;
        const pens=[];
        for(let dy=0;dy<tile;dy++)for(let dx=0;dx<tile;dx++) {
          const col=image[top+dy][left+dx];
          const errors=pal.map((c,p)=>distance(col,c)*(p===0&&col!==bg?1.9:1));
          const best=Math.min(...errors);
          const emission=col[1]-Math.max(col[0],col[2]);
          cost+=best*(emission>22?5:1);
          pens.push(errors.indexOf(best));
        }
        return {cost,index,pens};
      });
      const pinned=inks[(direction==='Chasm'?7:0)+kind]?.[top/8]?.[left/8];
      const best=pinned>=0?options[+pinned]:options.sort((a,b)=>a.cost-b.cost)[0];
      line.push(best.index);
      best.pens.forEach((pen,i)=>grid[top+(i>>3)][left+(i&7)]=pen);
    }
    cells.push(line);
  }
  finish((direction==='Chasm'?7:0)+kind,grid);
  return {name:names[kind],palettes:palettes.map(row=>row.join(' ')),
          map:cells.map(r=>r.join('')),pixels:grid.map(r=>r.join(''))};
}

import {inks,finish} from './finish.mjs';

const plates=[];
for(const direction of Object.keys(dims)) {
  const file=join(here,'../concepts/'+direction+'.png');
  const src=load(file);
  if(src.w!==1774||src.h!==887)throw Error('Concept size changed');
  const study={direction,sha256:createHash('sha256').update(readFileSync(file)).digest('hex'),
               plates:names.map((_,i)=>design(src,direction,i))};
  writeFileSync(join(out,direction.toLowerCase()+'.json'),JSON.stringify(study,null,2)+'\n');
  plates.push(...study.plates);
}
const scale=5;
png(join(out,'proof.png'),54*scale*4,54*scale*4,(px,py)=>{
  const x=Math.floor(px/scale)%54-3,y=Math.floor(py/scale)%54-3;
  const row=Math.floor(py/(54*scale)),col=Math.floor(px/(54*scale));
  const i=Math.floor(row/2)*7+(row%2)*4+col;
  if(x<0||y<0||x>=48||y>=48||row%2&&col===3)return bg;
  const plate=plates[i], pal=plate.map[y>>3][x>>3], pen=plate.pixels[y][x];
  return triplet(bgr(plate.palettes[pal].split(' ')[pen]));
});
