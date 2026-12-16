import {readFileSync as read, writeFileSync as save,mkdirSync as mkdir} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {deflateSync,crc32} from 'node:zlib';
import assert from 'node:assert/strict';
const home=process.env.HM+'/art/';mkdir(home,{recursive:true});
const src=x=>import(pathToFileURL(process.cwd()+'/mine/campaign/'+x+'.mjs'));
const pack=num=>{const b=Buffer.alloc(4);b.writeUInt32BE(num);return b;};
function chunk(key,bytes){
 const blob=Buffer.concat([Buffer.from(key),bytes]);
 return Buffer.concat([pack(bytes.length),blob,pack(crc32(blob))]);
}
const files={};
function write(name,width,height,rgb){
 assert.equal(rgb.length,width*height*3,name);assert(rgb.some(x=>x>40),name);
 const stride=width*3+1,raw=Buffer.alloc(height*stride);for(let i=0;i<height;i++)raw.set(rgb.subarray(i*(stride-1),(i+1)*(stride-1)),i*stride+1);
 save(home+name+'.png',Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),chunk('IHDR',Buffer.concat([pack(width),pack(height),Buffer.from([8,2,0,0,0])])),chunk('IDAT',deflateSync(raw,{level:9})),chunk('IEND',Buffer.alloc(0))]));
 files[name]=[width,height];
}
const page=(key,{rows,image})=>write(key,160,rows*8,image);
const {plates,plate}=await src('art/vignettes');[...plates,'road'].forEach((n,i)=>page(n,plate(i)));
const {panels,omen}=await src('art/omens');panels.forEach((n,i)=>page(n,omen(i)));
const {orra}=await src('../house/art/orra');
page('orra',orra());page('foundry',orra(true));
page('veil',(await src('../house/art/veil')).veil(true));
page('title',(await src('art/title')).cover());page('mail',(await src('art/mail')).mail());
const {restored}=await src('art/restored/restored');
// Read the actual CGB tile maps for the large animated plates.
for(const name of ['rider','director','broker','master','face0','face1','face2','face3','face4','face5']){
 const {palette,tiles,attributes,map}=restored(name);
 const rgb=Buffer.alloc(160*80*3);
 for(let y=0;y<80;y++)for(let x=0;x<160;x++){
  const cell=(y>>3)*20+(x>>3), attr=attributes[cell];
  const offset=16*(map[cell]+((attr&8)<<5))+2*((y&7)^((attr&64)?7:0));
  const bit=(x&7)^((attr&32)?0:7);
  const ink=((tiles[offset]>>bit)&1)|(((tiles[offset+1]>>bit)&1)<<1);
  const word=palette[(attr&7)*4+ink];
  for(let channel=0;channel<3;channel++)rgb[(y*160+x)*3+channel]=((word>>(5*channel))&31)<<3;
 }
 write(name,160,80,rgb);
}
const {cabinetCard}=await src('hours/portraits');for(let i=0;i<49;i++)page('officer'+i,cabinetCard(i));
const {preview,badge,figures}=await src('codex/specimens/sources');
const {icons,specimens}=await src('codex/specimens/plates');
const {background,foreground,bgr,atlas,decode}=await src('mine/press');
const bg=background.map(r=>r.map(bgr)),fg=foreground.map(r=>r.map(bgr));
const backdrop=[16,8,32];
function group(name,parts,{x=0,y=0,w=24,h=24,solid=false}={}){
 const arr=Buffer.alloc(w*h*3);for(let i=0;i<w*h;i++)arr.set(backdrop,i*3);
 for(const tile of parts){
   assert.equal(tile.pixels.length,64,name);
   for(let p=0;p<64;p++){
    const idx=tile.pixels[p],u=tile.x+(p%8)-x,v=tile.y+Math.floor(p/8)-y;
    if(!idx&&!solid)continue;
    if(u<0||v<0||u>=w||v>=h)continue;
    const word=tile.palette[idx];assert(Number.isInteger(word),name+' bad color '+idx);
    arr.set([0,5,10].map(n=>((word>>n)&31)<<3),(v*w+u)*3);
   }
 }
 write(name,w,h,arr);
}
for (const k of Object.keys(icons).slice(1)) {
 group('badge-'+k,[badge(k)],{w:8,h:8});
 group('preview-'+k,preview(k),{x:111,y:74});
}
for(const k of Object.keys(specimens).slice(1)){
 const parts=figures(k),x=Math.min(...parts.map(p=>p.x)),y=Math.min(...parts.map(p=>p.y));
 const w=Math.max(...parts.map(p=>p.x))+8-x,h=Math.max(...parts.map(p=>p.y))+8-y;
 group('show-'+k,parts,{x,y,w,h});
}
const {hoursActorStamps}=await src('hours/actors');
for(const a of hoursActorStamps)group(a.name,a.parts.map(p=>({...p,palette:fg[a.palette]})),{w:a.width,h:a.height});
const {hoursCells}=await src('hours/strata');
for(const a of hoursCells){
 group(a.name,a.pixels.map(({pixels,palette},i)=>({x:8*(i%3),y:8*Math.floor(i/3),palette:bg[palette||a.palette],pixels})),{solid:true});
 group(a.name+'-small',[{x:0,y:0,pixels:a.overview,palette:bg[a.palette]}],{w:8,h:8,solid:true});
}
const {actors}=await src('mine/actors');
const {machineDetail}=await src('hours/machines');
const at=atlas(1008),bodies=actors(at,116);
const {crew,wagons,crane}=machineDetail(at,bodies);
function assemble(name,patterns) {
 group(name,patterns.map((word,i)=>({x:8*(i%3),y:8*Math.floor(i/3),pixels:decode(at.data[word&2047],word),palette:bg[(word>>11)&7]})),{solid:true});
}
for(const [i,a] of bodies.entries()){
 if(i>=48)continue;
 const cols=a.name.includes('DRILL')?2:0;
 assemble('site-'+i,a.patterns);
 const full=[...a.patterns];[full[cols],full[cols+3]]=crew[i%16];
 assemble('staff-'+i,full);
}
save(home+'site-index.json',JSON.stringify(bodies.map(a=>a.name),null,2));
assemble('crane3',crane);
const player=read('acceptance/undertaking-hours/release/Undertaking.html','utf8');
const pic=Buffer.from(player.match(/background:url\("data:image\/png;base64,([A-Za-z0-9+/=]+)"\)/)[1],'base64');
save(home+'skyline.png',pic);files.skyline=[pic.readUInt32BE(16),pic.readUInt32BE(20)];
const header=read('mine/campaign/hours/marks.h','utf8');
const glyphs=header.split('mark_face[][7]={')[1].split('};')[0].match(/\{[^}]+\}/g).map(s=>s.slice(1,-1).split(',').map(Number));
save(home+'marks.json',JSON.stringify(glyphs));
save(home+'index.json',JSON.stringify(files));
console.log('Exported '+Object.keys(files).length+' native illustrations',files.skyline);

const {strata}=await src('mine/strata');
const roles=Array.from(read('mine/src/zoom_assets.h','utf8').matchAll(/^    ZOOM_BG_(\w+),/gm),m=>m[1]);
for(const [n,ink]of Object.entries({SHALE_A:1,SLATE_B:2,IRON_A:4,VIOLET_A:6,BEDDING_C:2,IRONSTONE_A:3,COPPER_B:5,VIOLET_ORE:6,SHAFT_HEAD:4,RAIL_LIT:3,RAIL_FAST_LIT:3,GALLERY_FLOOR_LIT:3,GALLERY_LAMP:3,PLANT_BOILER_GALLERY:5,AIR_STRUT:2,BEDROCK:4})){
 const p=strata(n,roles.indexOf(n));if(p)group('field-'+n,p.map(({pixels,palette},i)=>({x:8*(i%3),y:8*Math.floor(i/3),palette:bg[palette||ink],pixels})),{solid:true});
}
save(home+'index.json',JSON.stringify(files));
