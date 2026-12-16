// Export the complete animated states for native LCD verification.
import {restored} from '../../../../mine/campaign/art/restored/restored.mjs';
import {veil} from '../../../../mine/house/art/veil.mjs';
import {shiftFace,numerals} from '../../../../mine/campaign/hours/dial.mjs';
import {mkdirSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import assert from 'node:assert/strict';
const out=process.argv[2];
mkdirSync(out,{recursive:true});
const subjects=['rider','face0','face1','face2','face3','face4','face5','director','broker','master','veil'];
for (const key of subjects) {
  const {map,tiles,palette,attributes,patches}=key==='veil' ? veil(true) : restored(key);
  for(let mask=0;mask<8;mask++){
    const ids=map.slice();
    for(const [group,x,y,base,alternate] of patches){
      assert.equal(ids[20*y+x],base);
      assert(x<17 || y>=3);
      if(mask & group) ids[20*y+x]=alternate;
    }
    const rgb=Buffer.alloc(160*80*3);
    for(let y=0;y<80;y++)for(let x=0;x<160;x++){
      const i=(y>>3)*20+(x>>3), a=attributes[i];
      const row=(y&7)^(a&64 ? 7 : 0);
      const bit=(x&7)^(a&32 ? 0 : 7);
      const j=(ids[i]+(a&8)*32)*16+row*2;
      const c=palette[4*(a&7)+(tiles[j]>>bit&1)+2*(tiles[j+1]>>bit&1)];
      for(let p=0;p<3;p++) rgb[(y*160+x)*3+p]=(c>>(p*5)&31)<<3;
    }
    writeFileSync(join(out,key+'-'+mask+'.rgb'),rgb);
  }
}
const ink=restored('rider').palette.slice(0,4).map(c=>[0,5,10].map(s=>(c>>s&31)<<3));
writeFileSync(join(out,'faces.json'),JSON.stringify({subjects,ink,numerals,faces:[0,1,2,3].map(shiftFace)}));
