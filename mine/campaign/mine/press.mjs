// Indexed integer pens. A drawing is already at its cartridge resolution.
// The last two bits of a pen are the printed shade. The high bits identify
// its ramp when an illustration crosses tile palettes.
export const rgb=hex=>[16,8,0].map(n=>parseInt(hex,16)>>n&255);
export const bgr=hex=>{
  const [r,g,b]=rgb(hex);
  return (r>>3)|((g>>3)<<5)|((b>>3)<<10);
};
export const background=[
  '160f22 693757 e49759 ffe6b4', // dialogue
  '110e20 241a35 3a294b 63405a', // wine shale
  '100d21 211d38 3b375b 696083', // slate
  '120e22 47233c a65345 ffbb60', // brass ore and galleries
  '101022 232b43 475773 b0bac0', // iron and machinery
  '140d23 502138 b63651 ff9467', // garnet and boiler
  '0e0b20 292041 4f486b 39f4ac', // foxfire, reused above ground
  '100c1e 56273d c57344 ffda8e'  // HUD
].map(p=>p.split(' '));
export const foreground=[
  '000000 26142c cd7241 ffe191', // brass
  '000000 301531 c14a4b ffb455', // copper
  '000000 281536 15bc88 bdffc0', // luminous
  '000000 381332 fe3069 ffc19d', // chitin
  '000000 241330 c77d63 ffe3a2', // worn
  '000000 180d25 54b4bf ecfff6', // glass
  '000000 30233c 68405a a15b68'  // smoke
].map(p=>p.split(' '));
export function rand(seed) {
  return n=>{
    seed=(Math.imul(seed,1103515245)+12345)>>>0;
    return (seed>>>8)%n;
  };
}
export function sheet(w,h){
  const ink=new Uint8Array(w*h),forced=new Int8Array((w*h)>>6).fill(-1);
  function dot(c,x,y){
    if(x>=0&&y>=0&&x<w&&y<h)ink[x+y*w]=c;
  }
  function rect(c,x,y,r,t){
    for(let j=Math.max(0,y);j<=Math.min(h-1,t);j++)
      for(let i=Math.max(0,x);i<=Math.min(w-1,r);i++)ink[j*w+i]=c;
  }
  function line(c,x,y,...path){
    dot(c,x,y);
    for(let v=0;v<path.length;v+=2) {
      const r=path[v],t=path[v+1],n=Math.max(Math.abs(r-x),Math.abs(t-y));
      if(!Number.isInteger(n))throw Error('noninteger stroke');
      for(let i=1;i<=n;++i)dot(c,Math.round(x+(r-x)*i/n),Math.round(y+(t-y)*i/n));
      x=r;y=t;
    }
  }
  function poly(c,...path) {
    const count=path.length;
    if(count%2)throw Error('polygon');
    const ys=path.filter((_,i)=>i&1);
    for(let y=Math.max(0,Math.min(...ys));y<=Math.min(h-1,Math.max(...ys));y++){
      const spans=[];
      for(let p=0;p<count;p+=2) {
        const q=(p+2)%count,x=path[p],a=path[p+1],r=path[q],b=path[q+1];
        if((a<=y&&b>y)||(b<=y&&a>y))spans.push(x+(y-a)*(r-x)/(b-a));
      }
      spans.sort((a,b)=>a-b);
      for(let i=0;i<spans.length;i+=2)rect(c,Math.ceil(spans[i]),y,Math.floor(spans[i+1]),y);
    }
    line(c,...path,path[0],path[1]);
  }
  function oval(c,x,y,u,v=u){
    if(v===0){rect(c,x-u,y,x+u,y);return}
    for(let j=-v;j<=v;j++){
      const r=Math.round(u*Math.sqrt(1-j*j/(v*v)));
      rect(c,x-r,y+j,x+r,y+j);
    }
  }
  function hatch(c,x,y,r,t,e=2,phase=0){
    for(let j=y;j<=t;j++)for(let i=x;i<=r;i++)if((j+i+phase)%e===0)dot(c,i,j);
  }
  function lock(c,x,y,r=x,t=y){
    for(let j=Math.max(0,y>>3);j<=Math.min((h>>3)-1,t>>3);j++)
      for(let i=Math.max(0,x>>3);i<=Math.min((w>>3)-1,r>>3);i++)forced[i+j*(w>>3)]=c;
  }
  function stamp(x,y,...rows){
    for(let j=0;j<rows.length;j++)for(let i=0;i<rows[j].length;i++)
      if(rows[j][i]!=='.')dot(parseInt(rows[j][i],16),x+i,y+j);
  }
  function read(x,y){
    return Array.from({length:64},(_,i)=>ink[(y+(i>>3))*w+x+(i&7)]);
  }
  function tiles(){
    return Array.from(forced,(palette,i)=>({palette:Math.max(palette,0),pixels:read(i%(w>>3)*8,Math.floor(i/(w>>3))*8)}));
  }
  return {ink,w,h,forced,dot,rect,line,poly,oval,hatch,lock,stamp,read,tiles};
}

export function encode(pixels){
  if(pixels.length!==64||pixels.some(p=>p<0||p>3))throw Error('tile ink');
  const bytes=[];
  for(let j=0;j<8;j++){
    let lo=0,hi=0;
    for(let i=0;i<8;i++){
      let c=pixels[j*8+i];
      lo=lo*2+(c&1);hi=hi*2+(c>>1);
    }
    bytes.push(lo,hi);
  }
  return bytes;
}

export function decode(bytes,flags=0){
  return Array.from({length:64},(_,i)=>{
    const n=i^((flags&0x4000)?7:0)^((flags&0x8000)?56:0);
    const mask=128>>(n&7),y=(n>>3)*2;
    return (bytes[y]&mask?1:0)+(bytes[y+1]&mask?2:0);
  });
}

export function atlas(limit,allowFlip=true){
  const data=[],table=new Map();
  function add(pixels,palette=0){
    const key=pixels.join('');
    let entry=table.get(key);
    if(entry===undefined){
      entry=data.length;
      if(entry>=limit)throw Error('Pattern page overflow at '+entry);
      data.push(encode(pixels));
      table.set(key,entry);
      if(allowFlip)for(let mask of [7,56,63]){
        const flip=pixels.map((_,i)=>pixels[i^mask]).join('');
        if(!table.has(flip))table.set(flip,entry|(mask&7?0x4000:0)|(mask&56?0x8000:0));
      }
    }
    return entry|(palette<<11);
  }
  add(Array(64).fill(0));
  return {data,add};
}
