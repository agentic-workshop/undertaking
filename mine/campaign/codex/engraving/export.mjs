// node campaign/codex/engraving/export.mjs BUILD_DIRECTORY [--proof]
// All existing House illustrations keep their original loaders. The two
// anonymous map strips are the only additional BG tiles in this bank.
import assert from 'node:assert/strict';
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {city} from '../../art/city.mjs';
import {region} from '../../art/region.mjs';
import {banners} from './banners.mjs';

const destination=process.argv[2];
assert(destination,'Supply a build directory');
mkdirSync(destination,{recursive:true});
const save=(name,value)=>writeFileSync(join(destination,name),value);
const header=readFileSync(new URL('../../album.h',import.meta.url),'utf8');
const ids=header.split('enum Illus {')[1].split('};')[0].match(/I_\w+/g);
const excerpt=readFileSync(new URL('./engraving.h',import.meta.url),'utf8');
const sources={
  // Three separate industrial frontage cuts in editorial order. No street
  // address or ownership marker is consulted, even on a live journal page.
  DISTRICT:[city([0,1,2,3,4,5,6,7,8],0),0,'city.mjs, model street, age 0'],
  // A single railway and the river. The mountain, its eye and the lower
  // chapel are deliberately outside this excerpt.
  ATLAS:[region(1),3,'region.mjs, example 1'],
};
for(const [key,[id,rows]] of Object.entries(banners)){
  if(key in sources)assert(excerpt.includes('I_'+key+'='+id)&&rows===5,key);
  else assert.equal(ids[id],'I_'+key,key);
}
const bytes=(data,w=16)=>data.map((v,i)=>(i%w?' ':'\n    ')+v+',').join('');
let code=`/* Static crops from campaign/codex/engraving/export.mjs */
#include "codex/engraving/engraving.h"
#include "house.h"
#include "hal.h"
`;
let cases='';
const proof=[];
for(const [key,[page,top,source]] of Object.entries(sources)){
  const name=key.toLowerCase();
  const tiles=[],map=[],attr=[],base=top*20,seen=new Map();
  for(let n=base;n<base+100;n++){
    // Fold bank one back into the local five-row pattern strip. Preserve
    // every flip and palette bit of the cartridge's original window cell.
    const a=page.attributes[n],id=page.map[n]+((a&8)<<5);
    assert((id+1)*16<=page.tiles.length);
    if(!seen.has(id)){
      seen.set(id,tiles.length/16);
      tiles.push(...page.tiles.slice(id*16,id*16+16));
    }
    map.push(seen.get(id));
    attr.push(a&~8);
  }
  const count=tiles.length/16;
  assert(count>0&&count<=100&&page.palette.length===32);
  assert(page.palette.every(c=>c>=0&&c<32768));
  code+='static const uint16_t '+name+'_ink[]={'+bytes(page.palette,4)+'\n};\n';
  code+='static const uint8_t '+name+'_tiles[]={'+bytes(tiles)+'\n};\n';
  code+='static const uint8_t '+name+'_map[]={'+bytes(map,20)+'\n};\n';
  code+='static const uint8_t '+name+'_attr[]={'+bytes(attr,20)+'\n};\n';
  cases+='    case I_'+key+':\n        print_crop('+name+'_ink,'+name+'_tiles,'+name+'_map,'+name+'_attr,'+count+'u);\n        break;\n';
  proof.push({name,source,rows:[top,top+5],patterns:count,palette:page.palette});
  if(process.argv.includes('--proof')){
    const image=page.image.subarray(base*8*8*3,(base+100)*8*8*3);
    save(name+'.ppm',Buffer.concat([Buffer.from('P6\n160 40\n255\n'),image]));
  }
}
code+=`
static void print_crop(const uint16_t *ink,const uint8_t *tiles,
                       const uint8_t *map,const uint8_t *attr,uint8_t count)
{
    hal_bg_palettes(8u,ink);
    hal_zoom_bg_pattern(0,0,count,tiles);
    for (uint8_t y=0;y<5u;++y) {
        uint8_t at=y*20u;
        hal_window_row(0,y,20u,map+at,attr+at);
    }
}

void codex_engrave(uint8_t art) MINE_BANKED
{
    house_video.count=0;
    switch (art) {
${cases}    default: house_video.invalid=1; break;
    }
}
`;
save('engraving.c',code);
if(process.argv.includes('--proof'))save('engravings.json',JSON.stringify(proof,null,2)+'\n');
