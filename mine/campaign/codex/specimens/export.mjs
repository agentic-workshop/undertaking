// node campaign/codex/specimens/export.mjs BUILD_DIRECTORY [--proof]
// A CGB pose occupies OBJ slots 5..39. The first 56 patterns stay clear
// for the House cursor, flags and interleaf. The generated bank contains
// only native 2bpp strips, RGB555 ramps, transfer lists and OAM commands.
import assert from 'node:assert/strict';
import {mkdirSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {encode} from '../../mine/press.mjs';
import {specimens,icons} from './plates.mjs';
import {figures,badge,preview,directory} from './sources.mjs';

const target=process.argv[2];
assert(target,'Supply a build directory');
mkdirSync(target,{recursive:true});
const save=(key,body)=>writeFileSync(join(target,key),body);
const markIds=Object.keys(icons),ids=Object.keys(specimens);
const proof={pages:{},badges:{},previews:{}};
const max={objects:0,line:0,patterns:0,ramps:0};
const listBase=56,portraitBase=104;
assert.equal(ids[0],'NONE');
assert.equal(markIds[0],'NONE');
assert.equal(figures('NONE').length,0);
assert(listBase+markIds.length<=portraitBase&&portraitBase+18<=128);
assert.throws(()=>figures('MISSING'));
assert.throws(()=>badge('MISSING'));

function check(cells,cursor){
  const lines=new Uint8Array(144),occupied=new Set();
  for(const {x,y,pixels,palette,source} of cells){
    assert(x>=0&&y>=0&&x+8<=160&&y+8<=144,source);
    assert(pixels.length===64&&pixels.every(c=>Number.isInteger(c)&&c>=0&&c<4),source);
    assert(palette.length===4&&palette.every(c=>Number.isInteger(c)&&c>=0&&c<32768),source);
    for(let n=0;n<8;n++)lines[y+n]++;
    for(const [j,shade] of pixels.entries())if(shade){
      const i=(y+(j>>3))*160+x+(j&7);
      assert(!occupied.has(i),'overlap at '+source);
      occupied.add(i);
    }
  }
  // The only other active sprite is the link or directory marker.
  for(let n=0;n<8;n++)lines[cursor+n]++;
  const peak=Math.max(...lines),objects=cells.length+1;
  assert(cells.length<=35&&peak<=10);
  max.line=Math.max(max.line,peak);
  max.objects=Math.max(max.objects,objects);
  return {objects,peak};
}

const numbers=(arr,w=16)=>arr.map((x,i)=>(i%w?' ':'\n    ')+x+',').join('');
const array=(name,body,wide=false)=>
  (name.startsWith("codex_")?"const ":"static const ")+(wide?'uint16_t':'uint8_t')+' '+name+'[]={'+numbers(body,wide?4:16)+'\n};\n';
const pool=[],ramps=[];
function intern(arr,value){
  const key=value.join(','),index=arr.findIndex(a=>a.join(',')===key);
  if(index>=0)return index;
  arr.push(value);
  return arr.length-1;
}
const lettermarks=markIds.map(badge),inkRefs=[];
const iconInk=lettermarks.map((o,id)=>{
  assert.equal(icons[markIds[id]],id);
  proof.badges[markIds[id]]=o;
  return intern(inkRefs,o.palette)?3:0;
});
assert.equal(inkRefs.length,2);
intern(ramps,inkRefs[1]);

const plans=[],transfers=[],entries=[],images=[];
function pack(cels,list=false){
  assert(cels.length===2);
  const key=JSON.stringify(cels);
  if(plans.includes(key))return plans.indexOf(key);
  const patterns=[],palettes=[];
  const states=cels.map(cells=>{
    const commands=[cells.length];
    for(const {x,y,palette,pixels} of cells){
      const pattern=intern(patterns,encode(pixels));
      const ink=intern(palettes,palette);
      commands.push(y+16,x+8,pattern,ink+(list?4:3));
    }
    return intern(images,commands);
  });
  assert(patterns.length<=(list?9:128-listBase));
  assert(palettes.length<=(list?2:5));
  const first=transfers.length;
  const local=[];
  for(const tile of patterns){
    const offset=intern(pool,tile),last=local.at(-1);
    if(last&&last[0]+last[1]===offset)last[1]++;
    else local.push([offset,1]);
  }
  transfers.push(...local);
  const inks=intern(images,[palettes.length,...palettes.map(r=>intern(ramps,r))]);
  entries.push(['runs+'+first,local.length,'cmd'+inks,...states.map(id=>'cmd'+id)]);
  plans.push(key);
  max.patterns=Math.max(max.patterns,list?markIds.length+18:patterns.length);
  max.ramps=Math.max(max.ramps,palettes.length+(list?2:0));
  return plans.length-1;
}
const pages=ids.map(key=>{
  const cels=[figures(key),figures(key,1)];
  const {labels,compact}=specimens[key];
  const measured=cels.map(cells=>check(cells,120));
  proof.pages[key]={labels,compact,cels,measured};
  return pack(cels);
});
assert(pages.every((n,i)=>n===i),'Duplicate specimen IDs');
const previews=markIds.map(key=>{
  const cel=preview(key);
  proof.previews[key]=cel;
  for(let focus=0;focus<8;focus++)check(directory(Array(8).fill(key),focus),64+focus*8);
  return pack([cel,cel],true);
});
assert(entries.length<256&&ramps.length<256);
const room=listBase+markIds.length;
let src=`/* Native mine illustrations, packed by campaign/codex/specimens/export.mjs. */
#include "codex/specimens/plates.h"
#include "hal.h"
#include <gb/gb.h>

typedef struct {
    const uint8_t *data;
    uint8_t count;
} Strip;
typedef struct {
    const Strip *jobs;
    uint8_t count;
    const uint8_t *inks,*base,*alternate;
} Figure;

/* Declare named strips before the painters. Emit their initializers last
 * so SDCC does not expand a whole atlas while resolving a pointer. */
extern const uint8_t codex_badges[],codex_inks[],codex_previews[];
extern const uint16_t codex_stains[];
extern const Figure codex_plates[];

`;
let data="";
data+=array('codex_stains',ramps.flat(),true);
data+=array('patterns',pool.flat());
data+=array('codex_badges',lettermarks.flatMap(o=>encode(o.pixels)));
data+=array('codex_inks',iconInk);
data+=array('codex_previews',previews);
data+='static const Strip runs[]={\n'+transfers.map(([n,c])=>'    {patterns+'+(n*16)+','+c+'},').join('\n')+'\n};\n';
images.forEach((cmd,id)=>data+=array('cmd'+id,cmd));
data+='const Figure codex_plates[]={\n'+entries.map(row=>'    {'+row.join(',')+'},').join('\n')+'\n};\n';

src+=`
/* The running machinery uses two cels in one upload. A tick only moves
 * OBJ references. The reader keeps the page and lettering untouched. */
static void upload(const Figure *p,uint8_t first,uint8_t ink)
{
    const uint8_t *colors_used=p->inks;
    const Strip *s=p->jobs;
    uint8_t n=*colors_used++;
    while (n--) hal_obj_palette(ink++,codex_stains+4u*(*colors_used++));
    n=p->count;
    while (n--) {
        hal_extra_obj(first,s->count,s->data);
        first+=s->count;
        ++s;
    }
}

static void display(uint8_t slot,const uint8_t *o,uint8_t first)
{
    uint8_t shift=first==${portraitBase+9}u ? 2u : 0u;
    uint8_t n=*o++;
    while (n--) {
        hal_sprite(slot++,o[1],o[0],first+o[2],o[3]+shift);
        o+=4;
    }
    while (slot<40u) hal_hide_sprite(slot++);
}

void codex_load(uint8_t specimen) MINE_BANKED
{
    upload(codex_plates+specimen,${listBase}u,3u);
}

void codex_point(uint8_t specimen,uint8_t frame) MINE_BANKED
{
    const Figure *p=codex_plates+specimen;
    display(5u,(frame&16u) ? p->alternate : p->base,${listBase}u);
}

void codex_list(const uint8_t *icons,uint8_t count,uint8_t focus) MINE_BANKED
{
    uint8_t slot=5u;
    uint8_t row=focus&7u;
    /* Keep row marks resident on a focus-only move. Each aside has a
     * pair of palettes and nine tiles. Read the last slot from shadow
     * OAM so wrapping from an odd-length list also swaps buffers. */
    if (!(focus&64u)) {
        hal_obj_palette(3u,codex_stains);
        hal_extra_obj(${listBase}u,${room-listBase}u,codex_badges);
    }
    for (uint8_t i=0;i<count;++i) {
        uint8_t mark=icons[i];
        if (mark) hal_sprite(slot++,21u,80u+8u*i,${listBase}u+mark,codex_inks[mark]);
    }
    if ((focus&128u) && row<count) {
        const Figure *p=codex_plates+codex_previews[icons[row]];
        uint8_t swap=(focus&64u) && get_sprite_tile(slot)<${portraitBase+9}u;
        uint8_t first=swap ? ${portraitBase+9}u : ${portraitBase}u;
        upload(p,first,swap ? 6u : 4u);
        display(slot,p->base,first);
    } else {
        while (slot<40u) hal_hide_sprite(slot++);
    }
}
`;
save('specimens.c',src+data);
if(process.argv.includes('--proof'))save('specimens.json',JSON.stringify({...proof,max})+'\n');
console.log('Codex',ids.length-1,'specimens,',markIds.length-1,'badges,',pool.length,'patterns,',
  max.objects,'objects,',max.line,'per line including cursor');
