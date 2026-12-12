// Backdrop for the *outside* of the player. The lower 120 rows are
// the same engraved elevation as the in-game 3x lens, at dusk.
import {crc32,deflateSync} from 'node:zlib';
import {panorama} from '../mine/panorama.mjs';
import {background,rgb,sheet,rand} from '../mine/press.mjs';

const w=480,h=288;
const mix=(a,b,t)=>a.map((c,i)=>Math.round(c+(b[i]-c)*t));
function sky(y) {
  const stops=['141023','251731','48223d','76334d','cc5759','f6a463'];
  const n=Math.max(0,Math.min(4.9999,y/46));
  return mix(rgb(stops[Math.floor(n)]),rgb(stops[Math.ceil(n)]),n%1);
}

// A single RGB PNG with no dependency on a browser or a graphics package.
const word=n=>Buffer.from([n>>>24,n>>>16,n>>>8,n]);
function chunk(name,data) {
  const payload=Buffer.concat([Buffer.from(name),data]);
  return Buffer.concat([word(data.length),payload,word(crc32(payload))]);
}
export function skyline() {
  const a=sheet(w,h),roll=rand(55);
  const {dot,line,rect,oval}=a;
  const stars=['000000','654259','986268','e79877','ffdb90','ffd6af'].map(rgb);
  for(let i=0;i<310;i++){
    const x=roll(w),y=roll(153);
    dot(1+roll(3),x,y);
    if(!(i%19)){
      line(2,x-2,y,x+2,y);line(2,x,y-3,x,y+3);
      dot(3,x,y+1);dot(3,x,y-1);dot(5,x,y);
    }
  }
  // Wisps, hail and high cinder.
  for(let i=0;i<76;i++){
    const x=roll(w+40)-40,y=68+roll(98),d=roll(42)+5;
    rect(6,x,y,x+d,y+roll(2));
    rect(6,x+6,y-1,x+Math.floor(d*.7),y-1);
    line(7,x+roll(6),y+1,x+roll(13),y+1);
    dot(7,x+d+3,y);
  }
  // An eclipsed moon with a tarnished corona.
  for(let i=0;i<36;++i){
    const x=Math.sin(i*Math.PI/18),y=Math.cos(i*Math.PI/18);
    const r=18+(i%3===0?9:roll(6));
    line(1,63+Math.round(x*17),89+Math.round(y*17),63+Math.round(x*r),89+Math.round(y*r));
  }
  oval(2,63,89,16);oval(8,63,89,15);oval(3,63,89,14);oval(4,63,89,13);
  oval(8,66,86,13);oval(9,66,86,12);
  for(const [x,y] of [[46,91],[40,93],[73,83],[56,103]])line(7,x,y,x+16,y);
  const tiles=panorama(2),palette=background.flat().map(rgb);
  palette[25]=rgb('1b122c');palette[26]=rgb('813957');palette[27]=rgb('ffb366');
  const pixels=Buffer.alloc((3*w+1)*h);
  for(let y=0;y<h;++y) {
    const base=sky(y);
    for(let x=0;x<w;++x) {
      const ink=a.ink[x+y*w],j=y-h+120;
      let color=base;
      if(j>=0){
        const tile=tiles[(j>>3)*60+(x>>3)];
        const id=tile.palette*4+tile.pixels[(j&7)*8+(x&7)];
        if(id!==24)color=palette[id];
      }else if(ink){
        color=ink<=5?stars[ink]:ink===6?sky(y-8):ink===7?sky(y+14):
          ink===8?rgb('4a253b'):rgb('21162b');
      }
      pixels.set(color,(3*w+1)*y+x*3+1);
    }
  }
  return Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),
    chunk('IHDR',Buffer.concat([word(w),word(h),Buffer.from([8,2,0,0,0])])),
    chunk('IDAT',deflateSync(pixels,{level:9})),chunk('IEND',Buffer.alloc(0))]);
}
