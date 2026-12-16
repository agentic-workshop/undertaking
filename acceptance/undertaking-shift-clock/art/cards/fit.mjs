// Fit seven whole portraits to 32 × 40 RGB555 cartridge prints.
import {execFileSync} from 'node:child_process';
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {join} from 'node:path';

const output=process.argv[2];
if(!output)throw Error('Usage: node fit.mjs <output directory>');
const art=new URL('../restoration/art/',import.meta.url);
const size=[[1774,887],[1448,1086]];
const sources=['city','cast'].map((name,i)=>{
  const pix=execFileSync('magick',[fileURLToPath(new URL(name+'.png',art)),'-depth','8','RGB:-'],{maxBuffer:6000000});
  if(pix.length!==size[i][0]*size[i][1]*3)throw Error('Unexpected image dimensions');
  return pix;
});
// Crop centres and heights in source pixels. Trace the edges of the continuous
// body in its scene so the print uses steady cabinet shadow instead of scenery.
const portraits=[
  {centre:443, top:0, height:443, bound:[0,0,887,442], mask:[
    299,0, 635,0, 660,26, 662,64, 649,108, 670,143, 666,154, 634,157, 637,180, 656,217, 640,230, 630,212, 620,208, 625,224, 636,251, 631,279, 611,304, 617,332, 601,334, 603,304, 618,270, 611,233, 600,224, 587,241, 577,271, 581,289, 570,308, 547,327, 527,336, 488,337, 491,345, 535,366, 566,377, 595,383, 591,407, 586,442, 80,443, 122,409, 171,380, 176,351, 194,315, 220,306, 239,307, 210,287, 200,272, 192,251, 191,231, 216,216, 208,201, 196,197, 197,183, 227,165, 233,157, 229,143, 212,112, 212,85, 229,61, 251,36, 278,16,
  ]},
  {centre:361, top:0, height:361, bound:[0,0,724,360], mask:[
    255,1, 399,-2, 461,14, 500,33, 525,90, 544,72, 546,82, 533,105, 514,124, 477,140, 543,149, 594,140, 604,160, 600,170, 544,157, 475,156, 465,177, 499,179, 526,194, 561,214, 581,233, 591,259, 573,275, 571,286, 596,290, 628,316, 640,343, 629,359, 117,361, 142,337, 212,310, 253,300, 267,285, 272,272, 250,265, 216,250, 194,239, 180,245, 173,231, 166,224, 164,192, 184,181, 183,174, 155,166, 147,141, 165,110, 161,82, 180,50, 216,34, 226,15,
  ]},
  {centre:1116, top:0, height:361, bound:[724,0,1448,360], mask:[
    955,0, 1215,-1, 1231,18, 1230,41, 1212,61, 1219,79, 1219,109, 1226,131, 1218,153, 1222,175, 1235,194, 1230,231, 1228,242, 1254,249, 1277,291, 1278,316, 1325,326, 1373,349, 1390,363, 752,362, 773,336, 809,320, 871,299, 886,283, 903,249, 926,234, 945,228, 946,216, 931,201, 919,183, 918,163, 929,142, 932,123, 921,104, 924,70, 937,56, 930,42,
  ]},
  {centre:371, top:361, height:362, bound:[0,361,724,724], mask:[
    318,361, 523,359, 574,373, 592,395, 613,401, 644,427, 659,452, 652,465, 627,446, 601,434, 602,459, 623,483, 628,500, 615,507, 587,489, 576,482, 565,492, 593,510, 611,533, 594,563, 577,575, 581,589, 563,608, 537,617, 509,623, 496,646, 516,658, 535,660, 571,664, 616,684, 663,714, 672,724, 132,725, 139,709, 170,701, 204,683, 224,671, 247,665, 273,674, 297,653, 309,645, 304,632, 266,627, 255,617, 249,600, 244,575, 250,555, 239,544, 229,539, 230,526, 246,510, 251,492, 245,479, 250,460, 264,445, 258,441, 244,439, 232,430, 233,405, 250,394, 265,382, 280,372,
  ]},
  {centre:1139, top:360, height:364, bound:[724,361,1448,724], mask:[
    1032,359, 1167,360, 1194,378, 1216,408, 1223,437, 1213,452, 1215,472, 1207,503, 1234,502, 1247,503, 1252,510, 1260,514, 1274,529, 1285,543, 1300,556, 1329,635, 1347,654, 1353,667, 1382,685, 1417,725, 760,726, 783,696, 840,672, 904,651, 947,624, 970,584, 982,573, 979,564, 965,536, 961,485, 967,467, 980,462, 980,448, 966,448, 961,437, 965,411, 987,385, 1006,364,
  ]},
  {centre:334, top:723, height:363, bound:[0,724,724,1086], mask:[
    161,723, 448,722, 469,744, 469,760, 481,771, 491,791, 489,806, 507,823, 504,844, 495,857, 499,878, 486,897, 500,920, 507,939, 488,962, 492,976, 496,999, 486,1023, 462,1044, 466,1054, 493,1070, 508,1086, 100,1087, 105,1070, 123,1051, 135,1032, 103,1022, 88,1000, 85,977, 103,962, 116,946, 106,925, 114,914, 100,907, 84,894, 78,857, 91,839, 110,812, 127,783, 139,748,
  ]},
  {centre:1090, top:722, height:364, bound:[724,724,1448,1086], mask:[
    959,722, 1164,723, 1211,756, 1289,764, 1317,769, 1326,779, 1324,788, 1308,795, 1294,818, 1287,845, 1320,855, 1311,884, 1288,874, 1279,896, 1287,922, 1279,944, 1262,950, 1273,963, 1305,969, 1333,975, 1347,991, 1366,1018, 1394,1047, 1410,1087, 841,1087, 869,1046, 899,1019, 929,1008, 985,1005, 1005,994, 991,982, 975,979, 963,972, 954,950, 934,945, 924,935, 922,926, 895,918, 868,898, 847,878, 838,850, 845,828, 880,808, 929,787, 951,782, 957,753,
  ]},
];
const square=x=>x*x;
const gamut=v=>v<0?0:v>31?31:v;
const stamp=v=>v.map(x=>Math.round(gamut(x)));
const ink=hex=>hex.split(' ').map(h=>[0,2,4].map(i=>parseInt(h.slice(i,i+2),16)>>3));
const ramps=[ink('160f21 684050 e9a653 ffe5b2'),ink('181020 39283e 66465d a28686')];
function light([r,g,b]) {return .265*r+.617*g+.118*b}
function compare(a,b){
 const r=a[0]-b[0],g=a[1]-b[1],v=a[2]-b[2],y=r*.268+g*.601+v*.131;
 return y*y*3.05+r*r*.88+g*g*1.15+v*v*.76;
}
const dark=ramps[1][0];
const empty=dark.map(c=>c*8);
function scanlines(mask, bound) {
  const [x0,y0,x1,y1]=bound, rows=[];
  for(let y=y0;y<y1;y++) {
    const edges=[];
    for(let a=0,b=mask.length-2;a<mask.length;b=a,a+=2){
      const ay=mask[a+1],by=mask[b+1];
      if((ay>y)!==(by>y))edges.push(mask[a]+(mask[b]-mask[a])*(y-ay)/(by-ay));
    }
    edges.sort((a,b)=>a-b);
    rows[y]=new Uint8Array(x1);
    for(let k=0;k<edges.length;k+=2)rows[y].fill(1,Math.max(x0,Math.ceil(edges[k])),Math.min(x1,Math.ceil(edges[k+1])));
  }
  return rows;
}
function pixelsOf(id, adjustments) {
  const image=id===0?0:1;
  const {centre,top,height,bound,mask}=portraits[id];
  const {x=0,y=0,z=1,w=1}=adjustments;
  const pitch=height*z/40;
  const radius=pitch*.63;
  const rows=scanlines(mask,bound);
  const pixels=[];
  for(let y2=0;y2<40;y2++)for(let x2=0;x2<32;x2++){
    const sx=centre+x+(x2-15.5)*pitch*w, sy=top+y+(y2+.5)*pitch;
    const values=[0,0,0];let sum=0, body=0;
    for(let yy=Math.floor(sy-radius);yy<=sy+radius;yy++)for(let xx=Math.floor(sx-radius);xx<=sx+radius;xx++){
      const weight=Math.max(0,1-(square(xx-sx)+square(yy-sy))/(radius*radius));
      if(!weight)continue;
      const inside=rows[yy]?.[xx];
      const address=3*(yy*size[image][0]+xx);
      for(let c=0;c<3;c++)values[c]+=(inside?sources[image][address+c]:empty[c])*weight;
      if(inside)body+=weight;
      sum+=weight;
    }
    const p=values.map(v=>v/sum);
    pixels.push({x:x2,y:y2,bg:body/sum<.25,p});
  }
  for(const {x,y,p,bg} of pixels) {
    const i=y*32+x,o=pixels[i];
    const v=p.map((c,k)=>{
      const mean=((x?pixels[i-1].p[k]:c)+(x<31?pixels[i+1].p[k]:c)+(y?pixels[i-32].p[k]:c)+(y<39?pixels[i+32].p[k]:c))*.25;
      const sp=c+(c-mean)*.65;
      let t=sp+Math.min(12,Math.max(0,(sp-23)*.13));
      if(t>205)t=205+(t-205)*.86;
      return gamut(t/8.13);

    });
    if(id===4 && p[1]>p[0]+4 && p[1]>p[2]+3) {
      v[0]=gamut(v[0]*.92); v[1]=gamut(4+v[1]*1.22); v[2]=gamut(3+v[2]*1.12);
    }
    o.c=bg?dark:v;
    o.w=bg?5:(x>3&&x<29&&y>8&&y<30?1.5:1);
  }
  return pixels;
}
function nearest(c,p){
 let which=0,best=Infinity;
 for(let i=0;i<4;i++){const d=compare(c,p[i]);if(d<best){which=i;best=d}}
 return which;
}
function update(pix,p,passes){
 let inkset=p.map(a=>a.slice());
 for(let it=0;it<passes;it++){
   const sums=Array.from({length:4},()=>[0,0,0,0]);
   for(const v of pix){
    const n=nearest(v.c,inkset),s=sums[n];
    s[0]+=v.c[0]*v.w;s[1]+=v.c[1]*v.w;s[2]+=v.c[2]*v.w;s[3]+=v.w;
   }
   let moved=false;
   for(let i=0;i<4;i++){
    let z=sums[i];if(!z[3])continue;
    let c=stamp(z.slice(0,3).map(q=>q/z[3]));
    if(compare(c,dark)<9)c=dark;
    if(c.some((val,m)=>val!==inkset[i][m])) moved=true;
    inkset[i]=c;
   }
   if(!moved)break;
 }
 return inkset;
}
function split(set) {
 const boxes=[set];
 const mean=B=>{
  let s=[0,0,0,0];
  for(const q of B){s[3]+=q.w;for(let i=0;i<3;i++)s[i]+=q.c[i]*q.w}
  return s.slice(0,3).map(t=>t/Math.max(.001,s[3]));
 };
 const err=B=>{let m=mean(B);return B.reduce((v,q)=>v+compare(q.c,m)*q.w,0)};
 while(boxes.length<4){
  let k=0,score=-1;
  boxes.forEach((b,i)=>{const e=err(b);if(e>score&&b.length>1){k=i;score=e}});
  const current=boxes.splice(k,1)[0];
  let best,loss=Infinity;
  for(let fn of [light,c=>c[0],c=>c[0]-c[2]]){
   const sorted=current.slice().sort((a,b)=>fn(a.c)-fn(b.c));
   for(let f of [.125,.25,.4,.5,.65,.75,.875]){
    const n=Math.max(1,Math.round(f*(sorted.length-1))),a=sorted.slice(0,n),b=sorted.slice(n);
    const l=err(a)+err(b);if(l<loss){loss=l;best=[a,b]}
   }
  }
  boxes.push(...best);
 }
 return update(set,boxes.map(b=>stamp(mean(b))),6);
}
function tileError(tile,p) {
 let cost=0;
 for(const q of tile)cost+=q.w*compare(q.c,p[nearest(q.c,p)]);
 return cost;
}
function makeup(id, adjustments){
 const pixels=pixelsOf(id, adjustments), tiles=Array.from({length:20},()=>[]);
 for(const pix of pixels)tiles[(pix.y>>3)*4+(pix.x>>3)].push(pix);
 const options=tiles.map(t=>split(t));
 let bestScore=Infinity,best;
 for(let start=0;start<9;start++){
  let seed=(id+191)*3003+start*317;let next=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)>>>5)/134217728;
  const inks=ramps.slice(); const avail=Array.from({length:20},(_,i)=>i);
  for(let j=0;j<5;j++){
   let w=-1,candidate;
   for(const k of avail){
    const improvement=Math.min(...inks.map(p=>tileError(tiles[k],p))) - tileError(tiles[k],options[k]);
    const s=improvement*(1+next()*start*.17);
    if(s>w){w=s;candidate=k}
   }
   if(candidate==null)candidate=avail[0];
   avail.splice(avail.indexOf(candidate),1); inks.push(options[candidate]);
  }
  let prev='',score=0;
  let choice=[];
  for(let it=0;it<15;it++){
   choice=[];score=0;
   for(const t of tiles){
    let cost=Infinity,which;
    for(let j=0;j<inks.length;j++){
     const d=tileError(t,inks[j]);
     if(d<cost){cost=d;which=j}
    }
    score+=cost;choice.push(which);
   }
   if(score<bestScore){bestScore=score;best=[inks.map(p=>p.map(c=>c.slice())),choice.slice()]}
   if(prev===choice.join('-'))break;prev=choice.join('-');
   for(let k=2;k<inks.length;k++){
    const group=tiles.filter((_,i)=>choice[i]===k).flat();
    if(group.length)inks[k]=update(group,inks[k],4);
   }
  }
 }
 const [table,map]=best;
 const colours=table.map(p=>p.slice().sort((a,b)=>light(a)-light(b)));colours[0]=ramps[0];colours[1]=ramps[1];
 return {inks:colours.slice(2).map(p=>p.map(c=>c.map(v=>(v<<3).toString(16).padStart(2,'0')).join('')).join(' ')),
         map,rows:Array.from({length:40},(_,y)=>Array.from({length:32},(_,x)=>nearest(pixels[y*32+x].c,colours[map[(y>>3)*4+(x>>3)]])).join(''))};
}

const treatments=[
  {x:14},   // Shaw. Keep both eyes, goggle rims and the scarf.
  {w:1.15}, // Voss. Include the outline of the brass earpiece.
  {x:14},   // Kurz. Retain the complete cheek and beard.
  {w:1.2,y:3,z:.96}, // Aster. Include her profile, curls and jade drop.
  {x:14},   // Rill. Keep the gloved hand with the two green lenses.
  {w:1.15}, // Cato. Make room for the face and cap ornament.
  {w:1.15}, // Fenn. Keep the hat brim and right eye mechanism.
];
const roster=readFileSync(new URL('../../../../mine/campaign/hours/leaders.c',import.meta.url),'utf8')
  .split('static const Candidate candidates')[1].split('};')[0];
const names=[...roster.matchAll(/\{"([^"]+)"/g)].map(([,name])=>name);
const header=[
  '// Seven established sitters cut from their whole illustrated scenes.',
  '// Each row is 32 two-bit ink numbers, and the map assigns one ramp',
  '// per 8 × 8 tile. Indices 0 and 1 use the cabinet brass and shadow.',
  'export const founders = [',
];
for(const [id,treatment] of treatments.entries()){
  const {inks,map,rows}=makeup(id,treatment);
  header.push('  {','    id: '+id+', name: '+JSON.stringify(names[id])+',','    inks: [',
    ...inks.map(p=>'      '+JSON.stringify(p)+','),'    ],','    map: '+JSON.stringify(map)+',',
    '    rows: [',...rows.map(p=>'      '+JSON.stringify(p)+','),'    ],','  },');
}
header.push('];','');
mkdirSync(output,{recursive:true});
writeFileSync(join(output,'portrait-founders.mjs'),header.join('\n'));
