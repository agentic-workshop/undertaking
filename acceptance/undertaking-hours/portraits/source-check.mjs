import {createHash} from 'node:crypto';
import {writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {cabinetCard, vocation} from '../../../mine/campaign/hours/portraits.mjs';

const target = process.argv[2];
if (!target) throw Error('Specify the scratch directory');
const seen = new Set();
const write = (path, data) => writeFileSync(join(target,path),data);
const report = [];
const house = [4130,10509,10909,23455];
for (let id=0;id<49;id++) {
  const card = cabinetCard(id);
  const salt = createHash('sha256').update(card.image).digest('hex');
  if (seen.has(salt) || !cabinetCard(id).image.equals(card.image)) throw Error(`Unstable or duplicate card ${id}`);
  seen.add(salt);
  if (card.rows!==5 || card.map.length!==100 || card.tiles.length>1600 || card.palette.length!==32 || card.patches.length)
    throw Error(`LCD allocation for card ${id}`);
  if (!house.every((value,i)=>card.palette[i]===value) || card.attributes.some(p=>p>7))
    throw Error(`Palette allocation for card ${id}`);
  report.push({id,role:id<48?vocation(id):null,tiles:card.tiles.length/16,sha256:salt});
  write(`card${id}.rgb`,card.image);
}
write('portrait-report.json',JSON.stringify(report,null,2)+'\n');
console.log(`Verified ${seen.size} distinct, deterministic five-row source cards`);
