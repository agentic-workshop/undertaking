// Lift the same 16-pixel circular cuts as the Ward Engine's receipt medals.
// Ask its own packer for the diagram. No chart, tile IDs or data tables
// from another build participate in a Codex build.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {mkdtempSync,readFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {decode} from '../../mine/press.mjs';
import {badges} from './badges.mjs';

function diagram(){
  const dir=mkdtempSync(join(tmpdir(),'undertaking-works-'));
  try {
    const tool=fileURLToPath(new URL('../../art/works.mjs',import.meta.url));
    execFileSync(process.execPath,[tool,dir]);
    const c=readFileSync(join(dir,'works.c'),'utf8');
    const table=name=>c.split(' '+name+'[] = {')[1].split('};')[0].match(/\d+/g).map(Number);
    const tiles=table('parts0'),map=table('ids0'),colors=table('colors');
    assert.equal(map.length,200);
    assert.equal(colors.length,32);
    return {colors,chart:map.map(id=>decode(tiles.slice(id*16,id*16+16)))};
  } finally {
    rmSync(dir,{recursive:true,force:true});
  }
}
const {colors,chart}=diagram();
// Diagram sockets and dominant RGB555 ramp. The chart uses a second
// socket colour at its edges. Each specimen keeps its material's three
// shades throughout, with OBJ pen zero reserved for the page.
const sockets={
  CINDER:[16,12,6],SALT:[16,36,5],ICHOR:[16,60,3],GLASS:[56,24,5],
  TONIC:[56,56,4],COIL:[96,24,0],SEAL:[144,40,3],
};
const ink=i=>colors.slice(i*4,i*4+4);
const goods=Object.fromEntries(Object.entries(sockets).map(([key,[cx,cy,ramp]])=>{
  const palette=ink(ramp);
  const tiles=Array.from({length:4},(_,i)=>{
    const x=(i%2)*8-8,y=(i>>1)*8-8;
    const pixels=Array.from({length:64},(_,j)=>{
      const u=x+j%8,v=y+(j>>3);
      if(u*u+v*v>64)return 0;
      const a=cx+u,b=cy+v;
      return chart[(b>>3)*20+(a>>3)][(b&7)*8+(a&7)];
    });
    assert(pixels.some(Boolean),key);
    return {x,y,palette,pixels,source:'WARE_'+key+'.'+i};
  });
  return [key,tiles];
}));

export const isGood=key=>Object.hasOwn(goods,key);
export function sample(key,cx,cy){
  return goods[key].map(o=>({...o,x:o.x+cx,y:o.y+cy}));
}
const signs=[
  ['...2....','...2....','...2....','2223222.','...2....','...2....','...2....','........'],
  ['........','....2...','.....2..','2222223.','.....2..','....2...','........','........'],
];
export function formula(labels,slots){
  const cells=labels.flatMap((label,i)=>{
    const {mid,iconX,row}=slots[i],key=label.toUpperCase();
    return [...sample(key,mid,72),{source:'WARE_'+key+'.4',x:iconX,y:row*8,
      palette:goods[key][0].palette,pixels:badges[key]}];
  });
  if(labels.length===3)signs.forEach((rows,i)=>{
    const pixels=Array.from(rows.join(''),c=>c==='.'?0:Number(c));
    cells.push({source:'WARE_SIGN.'+i,x:i?103:50,y:68,palette:ink(0),pixels});
  });
  return cells;
}
