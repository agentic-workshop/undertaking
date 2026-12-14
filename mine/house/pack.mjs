// Package the same .gbc for double-click play on a machine without GBDK.
// Only the hardware runner and controls live in the HTML. No game state or
// cartridge-specific symbol addresses are exposed to it.
import {readFileSync, writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
import {parseArgs} from 'node:util';
const {values:{campaign,trial,input,output}}=parseArgs({options:{
  campaign:{type:'boolean'}, trial:{type:'boolean'}, input:{type:'string'}, output:{type:'string'}
}});
if(trial&&!campaign)throw Error('Specify --campaign with --trial');
if ((input===undefined)!==(output===undefined))
  throw Error('Specify --input and --output together');
const out=trial?'build/campaign-trial':campaign?'build/campaign':'build/house';
const emulator='../SignalLostResearchStation/build/web/js';
const rom=readFileSync(input??join(out,campaign?'undertaking.gbc':'undertaking-house.gbc'));
const sha=createHash('sha256').update(rom).digest('hex');
const file=output??join(out,'Undertaking.html');
let template=readFileSync(campaign?'campaign/player.html':'house/player.html','utf8');
if(trial){
  const {trialPlayer}=await import('../campaign/trial/player.mjs');
  template=trialPlayer(template);
}
let packed=template
  .replace('/* RUNTIME */',()=>readFileSync(join(emulator,'binjgb.js'),'utf8'))
  .replace('/* LICENSE */',()=>readFileSync(join(emulator,'README.md'),'utf8'))
  .replace('BINJGB_WASM',readFileSync(join(emulator,'binjgb.wasm')).toString('base64'))
  .replace('CARTRIDGE_DATA',rom.toString('base64'))
  .replace('CARTRIDGE_SHA256',sha);
if(campaign){
  const {skyline}=await import('../campaign/player/skyline.mjs');
  const version=trial
    ?readFileSync('campaign/trial/journal.inc','utf8').match(/^#define JOURNAL_VERSION (\d+)$/m)
    :readFileSync('campaign/journal.c','utf8').match(/\bVERSION\s*=\s*(\d+)/);
  if(!version || rom[0x149]!==2) throw Error('Check campaign journal version or SRAM capacity');
  packed=packed.replace('CARTRIDGE_SKYLINE',skyline().toString('base64'))
    .replace('CARTRIDGE_SAVE_VERSION',version[1]);
}
writeFileSync(file,packed);
console.log(file,'embeds',sha);
