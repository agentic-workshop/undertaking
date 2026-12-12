// Package the same .gbc for double-click play on a machine without GBDK.
// Only the hardware runner and controls live in the HTML. No game state or
// cartridge-specific symbol addresses are exposed to it.
import {readFileSync, writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
const out='build/house';
const emulator='../SignalLostResearchStation/build/web/js';
const rom=readFileSync(join(out,'undertaking-house.gbc'));
const sha=createHash('sha256').update(rom).digest('hex');
const file=join(out,'Undertaking.html');
const packed=readFileSync('house/player.html','utf8')
  .replace('/* RUNTIME */',()=>readFileSync(join(emulator,'binjgb.js'),'utf8'))
  .replace('/* LICENSE */',()=>readFileSync(join(emulator,'README.md'),'utf8'))
  .replace('BINJGB_WASM',readFileSync(join(emulator,'binjgb.wasm')).toString('base64'))
  .replace('CARTRIDGE_DATA',rom.toString('base64'))
  .replace('CARTRIDGE_SHA256',sha);
writeFileSync(file,packed);
console.log(file,'embeds',sha);
