// Render the four cartridge cels in all three body profiles at integer scale.
import {writeFileSync} from 'node:fs';
import {species,poses,actorOverview,hoursActorStamps} from '../../../../mine/campaign/hours/actors.mjs';
import {foreground} from '../../../../mine/campaign/mine/press.mjs';

const destination=process.argv[2];
if(!destination)throw Error('Provide an SVG output path');
const chasm=process.argv.includes('--chasm');
const boardWidth=1376, boardHeight=814, rowHeight=104, xStart=124, yStart=82;
const scale=3, cell=104, width=boardWidth, height=boardHeight;
const terrain='#241831', outline='#382747', label='#d2bbc5';
const parts=[];
const rect=(x,y,w,h,fill)=>parts.push(`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}"/>`);
const text=(x,y,size,copy)=>parts.push(`<text x="${x}" y="${y}" font-size="${size}" fill="${label}">${copy}</text>`);
const stamp=(x,y,w,h,tiles)=>{
  rect(x,y,cell-4,rowHeight-4,outline);
  rect(x+1,y+1,cell-6,rowHeight-6,terrain);
  const dx=x+((cell-w*scale)>>1)-2, dy=y+rowHeight-6-h*scale;
  for(const {x,y,pixels,palette} of tiles)for(let k=0;k<64;k++){
    const shade=pixels[k];
    if(shade)rect(dx+(x+(k&7))*scale,dy+(y+(k>>3))*scale,scale,scale,'#'+foreground[palette][shade]);
  }
};
rect(0,0,width,height,'#16111e');
text(18,29,22,`Undertaking  /  ${chasm?'Chasm':'Reliquary'} intrusions`);
for(const [k,title] of ['Overview','Detail','Crowd profile'].entries()){
  const left=xStart+k*4*cell;
  text(left,50,15,title);
  for(let t=0;t<4;t++)text(left+t*cell+7,72,12,poses[t]);
}
for(const [i,[name,reliquary,alternate]] of species.entries()){
  const palette=chasm ? alternate : reliquary;
  const top=yStart+i*rowHeight;
  const title=name.toLowerCase().split('_').map(s=>s[0].toUpperCase()+s.slice(1)).join(' ');
  text(18,top+54,14,title);
  for(let phase=0;phase<4;phase++){
    const a=actorOverview(name,phase);
    stamp(xStart+phase*cell,top,a.w,a.h,a.tiles().map(({pixels},n)=>({
      x:(n%2)*8,y:(n>>1)*8,palette,pixels
    })));
    for(let form=0;form<2;form++){
      const key=`${name}_${phase}${chasm?'_CHASM':''}`;
      const art=(form && hoursActorStamps.find(a=>a.name===key+'_NARROW')) ||
        hoursActorStamps.find(a=>a.name===key);
      stamp(xStart+(phase+4+4*form)*cell,top,art.width,art.height,art.parts);
    }
  }
}
writeFileSync(destination,`<svg width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" xmlns="http://www.w3.org/2000/svg" font-family="monospace" shape-rendering="crispEdges">${parts.join('')}</svg>\n`);
