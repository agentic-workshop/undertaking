// Package the same .gbc for double-click play on a machine without GBDK.
// Only the hardware runner and controls live in the HTML. No game state or
// cartridge-specific symbol addresses are exposed to it.
import {readFileSync, writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
import {parseArgs} from 'node:util';
const {values:{campaign,trial,hours,input,output}}=parseArgs({options:{
  campaign:{type:'boolean'}, trial:{type:'boolean'}, hours:{type:'boolean'},
  input:{type:'string'}, output:{type:'string'}
}});
if(trial&&hours)throw Error('Specify either --trial or --hours');
if(trial&&!campaign)throw Error('Specify --campaign with --trial');
if ((input===undefined)!==(output===undefined))
  throw Error('Specify --input and --output together');
const isCampaign=campaign||hours;
const edition=hours?'campaign-hours':trial?'campaign-trial':isCampaign?'campaign':'house';
const out=join('build',edition);
const emulator='../SignalLostResearchStation/build/web/js';
const rom=readFileSync(input??join(out,isCampaign?'undertaking.gbc':'undertaking-house.gbc'));
if(hours){
  const title=rom.subarray(0x134,0x143).toString('ascii').replace(/\0+$/,'');
  if(rom.length!==2*1024*1024||title!=='UNDERTAKINGHRS'||rom[0x143]!==0xc0||
     rom[0x147]!==0x1b||rom[0x148]!==6||rom[0x149]!==2){
    throw Error('Expected the 2 MiB CGB-only House of Hours cartridge with MBC5 and 8 KiB SRAM');
  }
  const header=rom.subarray(0x134,0x14d).reduce((sum,byte)=>sum-byte-1,0)&255;
  const total=rom.reduce((sum,byte)=>sum+byte,0)-rom[0x14e]-rom[0x14f];
  if(rom[0x14d]!==header||rom.readUInt16BE(0x14e)!==(total&65535))
    throw Error('House of Hours cartridge checksum mismatch');
}
const sha=createHash('sha256').update(rom).digest('hex');
const file=output??join(out,'Undertaking.html');
let template=readFileSync(isCampaign?'campaign/player.html':'house/player.html','utf8');
if(hours){
  const {hoursPlayer}=await import('../campaign/hours/player.mjs');
  template=hoursPlayer(template);
}else if(trial){
  const {trialPlayer}=await import('../campaign/trial/player.mjs');
  template=trialPlayer(template);
}
let packed=template
  .replace('/* RUNTIME */',()=>readFileSync(join(emulator,'binjgb.js'),'utf8'))
  .replace('/* LICENSE */',()=>readFileSync(join(emulator,'README.md'),'utf8'))
  .replace('BINJGB_WASM',readFileSync(join(emulator,'binjgb.wasm')).toString('base64'))
  .replace('CARTRIDGE_DATA',rom.toString('base64'))
  .replace('CARTRIDGE_SHA256',sha);
if(isCampaign){
  const {skyline}=await import('../campaign/player/skyline.mjs');
  const journal=readFileSync('campaign/journal.c','utf8');
  const editionVersion=hours?/^#define JOURNAL_VERSION (\d+)$/m:
    trial?/\bTRIAL_VERSION\s*=\s*(\d+)/:/\bVERSION\s*=\s*(\d+)/;
  const version=journal.match(editionVersion);
  if(!version || rom[0x149]!==2) throw Error('Check campaign journal version or SRAM capacity');
  packed=packed.replace('CARTRIDGE_SKYLINE',skyline().toString('base64'))
    .replace('CARTRIDGE_SAVE_VERSION',version[1]);
}
writeFileSync(file,packed);
console.log(file,'embeds',sha);
