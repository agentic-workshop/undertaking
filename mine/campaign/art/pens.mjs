import {readFileSync,writeFileSync} from 'node:fs';
export {page} from '../../house/art/ink.mjs';

// Survey and reticle share the cartridge's address table. There is no
// coordinate list in a second language to update when a road moves.
function table(file, name, length, size) {
  const source=readFileSync(new URL('../'+file+'.c',import.meta.url),'utf8');
  const row=source.split(' '+name+'[')[1]?.split('=')[1]?.split('};')[0] || '';
  const groups=Array.from(row.matchAll(/\{([^{}]+)(?:\}|$)/g),m=>m[1].split(',').map(Number));
  if (groups.length!==length || groups.some(g=>g.length!==size || g.some(n=>!Number.isInteger(n))))
    throw Error('Bad chart '+name);
  return groups;
}
export const road=table('survey','itinerary',16,8);

export function random(seed){
  let state=seed|0;
  return n=>{
    state=(Math.imul(1664525,state)+1013904223)>>>0;
    return Math.floor(n*state/4294967296);
  };
}

// Optional proof at LCD size. No part of the exporter reads it back.
export function proof(path,data){
  writeFileSync(path,Buffer.concat([Buffer.from('P6\n160 '+data.rows*8+'\n255\n'),Buffer.from(data.image)]));
}
