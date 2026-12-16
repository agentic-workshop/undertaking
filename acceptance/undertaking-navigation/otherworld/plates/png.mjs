// The two approved concept sheets are 8-bit RGB PNGs. Keep conversion
// independent of host colour profiles, platform resize filters or npm.
import {readFileSync,writeFileSync} from 'node:fs';
import {deflateSync,inflateSync} from 'node:zlib';

const signature=Buffer.from([137,80,78,71,13,10,26,10]);
function be32(n) {
  const b=Buffer.alloc(4);
  b.writeUInt32BE(n>>>0);
  return b;
}
function crc(b) {
  let c=0xffffffff;
  for(const v of b) {
    c^=v;
    for(let j=0;j<8;j++)c=c&1?(c>>>1)^0xedb88320:c>>>1;
  }
  return ~c>>>0;
}
function chunk(name,data) {
  const b=Buffer.concat([Buffer.from(name),data]);
  return Buffer.concat([be32(data.length),b,be32(crc(b))]);
}
export function png(path,w,h,pixel) {
  const stride=w*3+1, buf=Buffer.alloc(stride*h);
  for (let y=0;y<h;y++)for(let x=0;x<w;x++)buf.set(pixel(x,y),y*stride+x*3+1);
  writeFileSync(path,Buffer.concat([signature,
    chunk('IHDR',Buffer.concat([be32(w),be32(h),Buffer.from([8,2,0,0,0])])),
    chunk('IDAT',deflateSync(buf,{level:9})),chunk('IEND',Buffer.alloc(0))]));
}
function paeth(a,b,c) {
  const da=Math.abs(b-c), db=Math.abs(a-c), dc=Math.abs(a+b-2*c);
  return da<=db && da<=dc ? a : db<=dc ? b : c;
}
export function load(path) {
  const f=readFileSync(path), parts=[];
  if(!f.subarray(0,8).equals(signature)||f.subarray(24,29).join()!=[8,2,0,0,0].join())
    throw Error('Expected a non-interlaced RGB PNG');
  const w=f.readUInt32BE(16),h=f.readUInt32BE(20);
  for(let k=8;k<f.length;) {
    const n=f.readUInt32BE(k);
    if(crc(f.subarray(k+4,k+8+n))!==f.readUInt32BE(k+8+n))throw Error('Corrupt PNG');
    if(f.toString('ascii',k+4,k+8)==='IDAT')parts.push(f.subarray(k+8,k+8+n));
    k+=12+n;
  }
  const bytes=inflateSync(Buffer.concat(parts)), stride=w*3, raw=Buffer.alloc(h*stride);
  let j=0, p=0;
  for(let y=0;y<h;y++) {
    const filter=bytes[j++];
    if(filter>4)throw Error('Invalid PNG filter');
    for(let x=0;x<stride;x++,p++) {
      const a=x<3?0:raw[p-3], b=y?raw[p-stride]:0, c=y&&x>=3?raw[p-stride-3]:0;
      raw[p]=bytes[j++]+[0,a,b,(a+b)>>1,paeth(a,b,c)][filter];
    }
  }
  if(j!==bytes.length)throw Error('Invalid image extent');
  return {w,h,rgb(x,y) {
    const i=(x+y*w)*3;
    return [raw[i],raw[i+1],raw[i+2]];
  }};
}
