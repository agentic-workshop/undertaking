// A top, middle and quayside strip of 8 by 8 tiles. Each block has
// eight possible tenants, served in one contiguous VRAM transfer.
// The arcades in the middle are the permanent Exchange. The street
// selection stored in the save is also the address book for this art.
import {writeFileSync} from 'node:fs';
import {join} from 'node:path';
import assert from 'node:assert/strict';
import {city} from './city.mjs';

const columns=[0,7,13,20], rows=[0,5,9,14];
function glyph(plate, n) {
  return plate.tiles.slice(n*16,n*16+16);
}

export function townAtlas(target,head,print,report) {
  let declarations='', cases='';
  for (let age=0;age<3;++age) {
    const scenes=Array.from({length:8},(_,i)=>{
      const plan=Array(9).fill(i+(i>=4));
      plan[4]=4;
      return city(plan,age);
    });
    const movers=new Map();
    for (const scene of scenes) {
      assert.deepEqual(scene.palette,scenes[0].palette);
      for (const [group,x,y] of scene.patches) {
        const key=y*20+x;
        if(movers.has(key)) assert.equal(movers.get(key),group);
        movers.set(key,group);
      }
    }
    const patches=[];
    const idAt=[];
    let first=16;
    cases+='    case '+(56+age)+': ';
    for(let j=0;j<3;++j) {
      const fn='facade'+(3*age+j);
      declarations+='void '+fn+'(void) MINE_BANKED;\n';
      cases+=fn+'(); ';
      const top=rows[j],height=rows[j+1]-top;
      let c=head;
      let body='void '+fn+'(void) MINE_BANKED\n{\n    uint8_t t;\n';
      if(!j){
        c+='static const uint16_t palette[]={'+print(scenes[0].palette,4)+'\n};\n';
        body+='    hal_bg_palettes(8,palette);\n';
      }
      for(let i=0;i<3;++i) {
        const cell=j*3+i, left=columns[i], width=columns[i+1]-left;
        const count=height*width, block=[];
        const slots=cell===4 ? scenes.slice(0,1) : scenes;
        const bits=[],attrs=[],animated=[],at=patches.length;
        for (let n=0;n<count;++n) {
          const x=left+n%width, y=top+Math.floor(n/width);
          const key=20*y+x, tile=first+n;
          idAt[key]=tile;
          block.push(key);
          if(movers.has(key)) {
            assert(tile<256 && patches.length<16);
            patches.push([movers.get(key),x,y,tile,patches.length]);
          }
        }
        for(const slot of slots) {
          for(const key of block) {
            const tile=slot.map[key]+((slot.attributes[key]&8)<<5);
            bits.push(...glyph(slot,tile));
            attrs.push((slot.attributes[key]&7)|(idAt[key]>=256 ? 8 : 0));
            if (movers.has(key)) {
              const alt=slot.patches.find(([,x,y])=>key===20*y+x);
              animated.push(...glyph(slot,alt ? alt[4] : tile));
            }
          }
        }
        c+='static const uint8_t ids'+i+'[]={'+print(block.map(k=>idAt[k]&255),width)+'\n};\n';
        c+='static const uint8_t colors'+i+'[]={'+print(attrs,width)+'\n};\n';
        c+='static const uint8_t art'+i+'[]={'+print(bits)+'\n};\n';
        if(cell===4) body+='    t=0;\n';
        else body+='    t=R.street['+cell+']; if(t>4u) --t;\n';
        const changed=patches.length-at;
        if (changed) {
          c+='static const uint8_t motion'+i+'[]={'+print(animated)+'\n};\n';
          body+='    hal_zoom_bg_pattern(0,'+at+','+changed+',motion'+i+'+t*'+(16*changed)+'u);\n';
        }
        for(let offset=0;offset<count;) {
          const bank=(first+offset)>>8, id=(first+offset)&255;
          const length=Math.min(count-offset,256-id);
          body+='    hal_zoom_bg_pattern('+bank+','+id+','+length+',art'+i+'+t*'+(count*16)+'u+'+(16*offset)+'u);\n';
          offset+=length;
        }
        body+='    for (uint8_t y=0;y<'+height+'u;++y)\n'+
          '        hal_window_row('+left+',y+'+top+'u,'+width+',ids'+i+'+y*'+width+'u,colors'+i+'+t*'+count+'u+y*'+width+'u);\n';
        first+=count;
      }
      if(j===2){
        c+='static const HousePatch patches[]={\n'+patches.map(p=>'    {'+p.join(',')+'},\n').join('')+'};\n';
        body+='    house_video.count='+patches.length+';\n    memcpy(house_video.patch,patches,sizeof patches);\n';
      }
      writeFileSync(join(target,fn+'.c'),c+body+'}\n');
    }
    assert.equal(new Set(idAt).size,280);
    assert.equal(first,296);
    report.push({name:'borough'+age,rows:14,patterns:first-16+patches.length,patches:patches.length,layouts:40320});
    cases+='break;\n';
  }
  return {declarations,cases};
}
