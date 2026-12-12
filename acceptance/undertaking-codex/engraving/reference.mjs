// Repaint only public sources. Reading a hidden entry, a live survey,
// a district order or an officer roster must never become a test fixture.
// node acceptance/undertaking-codex/engraving/reference.mjs TMP_DIRECTORY
import assert from 'node:assert/strict';
import {mkdirSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {banners} from '../../../mine/campaign/codex/engraving/banners.mjs';
import {plate,plates} from '../../../mine/campaign/art/vignettes.mjs';
import {region} from '../../../mine/campaign/art/region.mjs';
import {city} from '../../../mine/campaign/art/city.mjs';
import {director} from '../../../mine/house/art/director.mjs';
import {broker} from '../../../mine/house/art/broker.mjs';
import {rider} from '../../../mine/house/art/rider.mjs';
import {master} from '../../../mine/house/art/master.mjs';

const out=process.argv[2];
assert(out,'Supply a directory for the reference tables');
mkdirSync(out,{recursive:true});
const face={BANK:director,CLUB:broker,RIDER:rider,MASTER:master};
const chart={DISTRICT:()=>city([0,1,2,3,4,5,6,7,8],0),ATLAS:()=>region(1)};
const manifest={};
for(const [name,[art,rows,topic]] of Object.entries(banners)){
  if(name==='NONE')continue;
  const index=plates.indexOf(name.toLowerCase());
  assert(Object.hasOwn(face,name)||Object.hasOwn(chart,name)||index>=0,name);
  const source=index>=0?plate(index):(face[name]||chart[name])();
  const top=name==='ATLAS'?24:0;
  const {palette,tiles,map,attributes,patches}=source;
  assert.equal(source.rows,Object.hasOwn(chart,name)?14:rows);
  const origin=index>=0?'campaign/art/vignettes.mjs#'+plates[index]:
    face[name]?'house/art/'+face[name].name+'.mjs':name==='ATLAS'?'campaign/art/region.mjs':'campaign/art/city.mjs';
  manifest[name]={art,rows,topic,origin,top,palette,tiles,map,attributes,patches};
  const rgb=source.image.subarray(top*160*3,(top+rows*8)*160*3);
  writeFileSync(join(out,name+'.rgb'),rgb);
}
writeFileSync(join(out,'public.json'),JSON.stringify(manifest));
