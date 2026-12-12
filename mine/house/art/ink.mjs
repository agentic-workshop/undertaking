// Integer pens for the cartridge artwork. All coordinates are LCD pixels.
// No source bitmaps, resampling, automatic gradients or subpixel strokes.
export const W = 160;
export const brass = '160f21 684050 e9a653 ffe5b2';

export function page(rows, inks) {
  const rgb = [brass, ...inks].map(s => s.split(' ').map(hex => {
    const c = parseInt(hex,16);
    return [c>>19, (c>>11)&31, (c>>3)&31];
  }));
  if (rgb.length !== 8 || rgb.some(p => p.length !== 4)) throw Error('palette count');
  const H = rows * 8;
  let pixels = new Uint8Array(W * H);
  const fixed = new Map(), cels = [];
  // The seven picture ramps share darks and midtones. Where strokes meet,
  // compare only these authored ramps at actual RGB555 precision.
  const options = rgb.map(p => rgb.flat().map(([r,g,b]) => {
    const costs = p.map(([R,G,B]) => 3*(R-r)**2 + 5*(G-g)**2 + 2*(B-b)**2);
    const error = Math.min(...costs);
    return { error, pen: costs.indexOf(error) };
  }));
  function dot(c,x,y) {
    if (x>=0 && y>=0 && x<W && y<H) pixels[x+y*W]=c;
  }
  function box(c,x,y,u,v) {
    for (let j=Math.max(0,y);j<=Math.min(H-1,v);j++)
      for (let i=Math.max(0,x);i<=Math.min(W-1,u);i++) pixels[i+j*W]=c;
  }
  function line(c,x,y,...path) {
    dot(c,x,y);
    for(let i=0;i<path.length;i+=2) {
      const u=path[i],v=path[i+1], n=Math.max(Math.abs(x-u),Math.abs(y-v));
      if (!Number.isInteger(n)) throw Error('fractional stroke');
      for (let j=1;j<=n;j++) dot(c,Math.round(x+(u-x)*j/n),Math.round(y+(v-y)*j/n));
      x=u; y=v;
    }
  }
  function plane(c,...points) {
    if(points.length%2) throw Error('missing point');
    for (let j=0;j<H;j++) {
      const xs=[];
      for(let i=0;i<points.length;i+=2){
        const k=(i+2)%points.length;
        const x=points[i], y=points[i+1], u=points[k], v=points[k+1];
        if ((y<=j && v>j) || (v<=j && y>j)) xs.push(x+(j-y)*(u-x)/(v-y));
      }
      xs.sort((a,b)=>a-b);
      for (let k=0;k<xs.length;k+=2) box(c,Math.ceil(xs[k]),j,Math.floor(xs[k+1]),j);
    }
    line(c,...points,points[0],points[1]);
  }
  function oval(c,x,y,w,h=w) {
    for(let j=-h;j<=h;j++) {
      const r=Math.floor(Math.sqrt(1-j*j/(h*h))*w+.32);
      box(c,x-r,y+j,x+r,y+j);
    }
  }
  function stamp(x,y,colors,...rows) {
    rows.forEach((row,j)=>[...row].forEach((s,i)=>{
      if(s==='.' || s===' ')return;
      const color = colors[parseInt(s,16)];
      if(color===undefined) throw Error('stamp '+s);
      dot(color,x+i,y+j);
    }));
  }
  // Dither only explicitly selected transition bands, keeping shape edges crisp.
  function hatch(c,x,y,u,v,period=2,phase=0) {
    for(let j=y;j<=v;j++) for (let i=x;i<=u;i++) if ((i+j+phase)%period===0) dot(c,i,j);
  }
  function lock(p,x,y,u=x,v=y) {
    for(let j=y>>3;j<=v>>3;j++) for(let i=x>>3;i<=u>>3;i++) fixed.set(i+j*20,p);
  }
  function cel(group,draw) {
    const original=pixels;
    pixels=original.slice();
    draw();
    cels.push({group,pixels});
    pixels=original;
  }

  function finish() {
    const tiles=[], attributes=[], map=[], patches=[];
    const cache=new Map();
    const image = Buffer.alloc(W*H*3);
    function store(bytes) {
      const key=bytes.join(',');
      if (!cache.has(key)) {
        cache.set(key, tiles.length/16);
        tiles.push(...bytes);
      }
      return cache.get(key);
    }
    for(let t=0;t<rows*20;t++) {
      const x=(t%20)*8, y=(t/20|0)*8;
      let p=fixed.get(t);
      if (p===undefined) {
        let loss=Infinity;
        for(let k=0;k<8;k++){
          let v=0;
          for(let j=0;j<8;j++)for(let i=0;i<8;i++) {
            const ink=pixels[(y+j)*W+x+i];
            v+=options[k][ink].error;
          }
          if(v<loss){loss=v;p=k;}
        }
      }
      function encode(src,preview){
        const bytes=[];
        for(let j=0;j<8;j++){
          let a=0,b=0;
          for(let i=0;i<8;i++){
            const pos=(y+j)*W+x+i;
            const pen=options[p][src[pos]].pen;
            a=(a<<1)|(pen&1); b=(b<<1)|(pen>>1);
            if (preview) rgb[p][pen].forEach((val,k)=>image[pos*3+k]=val<<3);
          }
          bytes.push(a,b);
        }
        return store(bytes);
      }
      const id=encode(pixels,true);
      map.push(id&255);
      attributes.push(p|(id>=256?8:0));
      for(const frame of cels){
        const alt=encode(frame.pixels,false);
        if(alt!==id) {
          if(id>=256 || alt>=256) throw Error('moving tile needs bank 0');
          patches.push([frame.group,x/8,y/8,id,alt]);
        }
      }
    }
    if(tiles.length/16>352) throw Error('art overlaps text tiles');
    return {rows, tiles, attributes, map, patches, image,
      palette:rgb.flat().map(([r,g,b])=>r+(g<<5)+(b<<10))};
  }
  return {dot,box,line,plane,oval,stamp,hatch,lock,cel,finish};
}
