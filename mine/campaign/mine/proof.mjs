// Draw a tile sheet to PPM for pixel inspection. The build never reads
// a proof. The final authority on placement, sprites and light is the ROM.
import {writeFileSync} from 'node:fs';
import {background,foreground,bgr} from './press.mjs';
import {light} from './yard.mjs';
export function proof(name,tiles,width,world=false,objects=false){
  const height=tiles.length/width;
  if(!Number.isInteger(height))throw Error('proof size');
  const pic=Buffer.alloc(width*height*64*3);
  const pals=(objects?foreground:background).map(p=>p.map(bgr));
  for(let j=0;j<height*8;j++){
    if(world){
      const [a,b,c,...ramp]=light(0,0);
      pals[6]=[ramp[Math.floor(j/(height===5?4:12))],a,b,c];
    }
    for(let i=0;i<width*8;i++){
      const {pixels,palette}=tiles[(j>>3)*width+(i>>3)];
      const value=pals[palette][pixels[(j&7)*8+(i&7)]];
      for(let k=0;k<3;k++)pic[((j*width*8+i)*3)+k]=((value>>(k*5))&31)*8;
    }
  }
  writeFileSync(name,Buffer.concat([Buffer.from('P6\n'+width*8+' '+height*8+'\n255\n'),pic]));
}
