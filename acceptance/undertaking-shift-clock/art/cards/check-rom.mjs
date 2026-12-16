// Decode the portrait tables from the two linked ROMs and compare their RGB555 prints.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs';
import {extname,join} from 'node:path';
import {cabinetCard} from '../../../../mine/campaign/hours/portraits.mjs';

const [romPath,out]=process.argv.slice(2);
if (!romPath || !out) throw Error('Usage: node check-rom.mjs <Hours ROM with sibling .noi> <output directory>');
const firstShift=new URL('../../../undertaking-first-shift/',import.meta.url);
const baselinePath=new URL('release/undertaking.gbc',firstShift);
const baselineSymbols=new URL('release/undertaking.noi',firstShift);
const baselineProof=JSON.parse(readFileSync(new URL('portraits/native-report.json',firstShift)));
const baselineDigest='185fe5a6e5d8b46abebe6531c28ca1576f622571bb50dc704f366276cb71ca07';

const width=160, height=40;
const digest=data=>createHash('sha256').update(data).digest('hex');

function readBank(rom,symbols,name) {
  const bank=symbols.get('b_'+name);
  const start=symbols.get('s__CODE_'+bank);
  const used=symbols.get('l__CODE_'+bank);
  assert.equal(start,bank*65536+0x4000,'Portrait section begins at the switchable bank window');
  assert(used>0 && used<=0x4000 && bank*0x4000+used<=rom.length,'Portrait section fits in the ROM');
  const bytes=rom.subarray(bank*0x4000,bank*0x4000+used);
  const call=symbols.get('_'+name)-start;
  assert(call>0 && call<used,'Portrait entry point belongs to its own bank');
  const local=name==='hours_portrait';
  // In the GBDK/SDCC build the public entry jumps to the private paint_card.
  // The local entry tests the 22-card split before its conditional jump.
  const entry=Buffer.from(local?'f8067efe16da':'f8067ec3','hex');
  assert(bytes.subarray(call,call+entry.length).equals(entry),'Expected Hours portrait entry instructions');
  const ptr=(at)=>bytes.readUInt16LE(at)-0x4000;
  const paint=ptr(call+entry.length);
  // The static tables have no symbols in .noi. Read their relocated addresses
  // from the ld instructions in paint_card and paint_strip (portraits-render.inc).
  function operand(at,opcode) {
    assert.equal(bytes[at],opcode,`Unexpected instruction at bank ${bank}, +${at.toString(16)}`);
    const address=ptr(at+1);
    assert(address>0 && address<paint,'Portrait table precedes paint_card');
    return address;
  }
  assert(bytes.subarray(0xa2,0xa8).filter((_,i)=>i!==1 && i!==5).equals(Buffer.from('c64f78ce','hex')),
    'Expected split immediate operand for the packed-pattern stream');
  const ramps=operand(paint+0x51,0x11), colours=operand(paint+0x39,0x11);
  const bands=operand(paint+0x05,0x01), lefts=operand(paint+0x93,0x11);
  const middles=operand(paint+0xb1,0x11), rights=operand(paint+0xd2,0x11);
  const offsets=operand(0x9c,0x11), compressed=(bytes[0xa3]+256*bytes[0xa7])-0x4000;
  const literal=operand(0x130,0x21);

  const size=(from,to,stride)=>{
    assert(to>from && (to-from)%stride===0,'Packed portrait table has whole rows');
    return (to-from)/stride;
  };
  const count=local?22:27;
  const rampCount=size(ramps,colours,8);
  assert.equal(size(colours,bands,8),count);
  assert.equal(size(bands,lefts,15),count);
  const strips=[[lefts,middles,8],[middles,rights,4],[rights,offsets,8]]
    .map(([from,to,span])=>({from,span,length:size(from,to,span*2)}));
  const offsetCount=size(offsets,compressed,2);
  const literalCount=size(literal,paint,16);
  assert(compressed<literal,'Packed stream precedes literal tile data');

  function pattern(cell) {
    const id=(cell>>5)&1023;
    if (!(cell&0x8000)) {
      assert(id<literalCount,'Literal pattern lies in its table');
      return bytes.subarray(literal+16*id,literal+16*(id+1));
    }
    assert(id<offsetCount,'Packed pattern offset lies in its table');
    let at=compressed+bytes.readUInt16LE(offsets+2*id);
    const tile=Buffer.alloc(16);
    for(let half=0;half<2;half++) {
      assert(at<literal,'Packed pattern begins inside its stream');
      const flags=bytes[at++];
      for(let bit=0;bit<8;bit++) if(flags&(1<<bit)) {
        assert(at<literal,'Packed pattern ends inside its stream');
        tile[half*8+bit]=bytes[at++];
      }
    }
    return tile;
  }

  function render(card) {
    const rgb=Buffer.alloc(width*height*3);
    for(let y=0;y<5;y++) {
      let x=0;
      for(const [slot,{from,span,length}] of strips.entries()) {
        const run=bytes[bands+15*card+3*y+slot];
        assert(run<length,'Card strip belongs to its table');
        for(let col=0;col<span;col++,x++) {
          const cell=bytes.readUInt16LE(from+2*(run*span+col));
          const palette=bytes[colours+8*card+(cell&7)];
          assert(palette<rampCount,'Card palette lies in its table');
          const tile=pattern(cell);
          for(let row=0;row<8;row++) {
            const tileRow=(cell&16)?7-row:row;
            const lo=tile[2*tileRow],hi=tile[2*tileRow+1];
            for(let dot=0;dot<8;dot++){
              const bit=(cell&8)?dot:7-dot;
              const pen=(lo>>bit&1)|((hi>>bit&1)<<1);
              const colour=bytes.readUInt16LE(ramps+8*palette+2*pen);
              const dest=((y*8+row)*width+x*8+dot)*3;
              for(let channel=0;channel<3;channel++) rgb[dest+channel]=(colour>>(5*channel)&31)<<3;
            }
          }
        }
      }
    }
    return rgb;
  }

  return {cards:Array.from({length:count},(_,id)=>render(id)),
    bank:{bank,usedBytes:used,freeBytes:0x4000-used,artBytes:paint-ramps,
      literalPatterns:literalCount,packedPatterns:offsetCount===1 && literal===compressed+1?0:offsetCount}};
}

function readRom(path,noi) {
  const rom=readFileSync(path);
  const symbols=new Map([...readFileSync(noi,'utf8').matchAll(/^DEF (\w+) (0x[0-9a-f]+)$/gim)]
    .map(([,name,value])=>[name,Number(value)]));
  const art=['hours_portrait','hours_portrait_reach'].map(label=>readBank(rom,symbols,label));
  return {sha256:digest(rom), banks:art.map(({bank})=>bank), cards:art.flatMap(({cards})=>cards)};
}

function bounds(a,b) {
  let x0=width,x1=-1,y0=height,y1=-1,count=0;
  for(let y=0;y<height;y++)for(let x=0;x<width;x++){
    const at=(y*width+x)*3;
    if(a[at]===b[at] && a[at+1]===b[at+1] && a[at+2]===b[at+2])continue;
    count++;
    x0=Math.min(x0,x); x1=Math.max(x1,x); y0=Math.min(y0,y); y1=Math.max(y1,y);
  }
  return {count, bounds:count?[x0,y0,x1,y1]:null};
}

const before=readRom(baselinePath,baselineSymbols);
const after=readRom(romPath,romPath.slice(0,romPath.length-extname(romPath).length)+'.noi');
assert.equal(before.sha256,baselineDigest,'Signed First Shift baseline hash');
function clockCorner(card) {
  // Compare below the top moulding. Its studs also take the sitter's colours.
  return Buffer.concat(Array.from({length:22},(_,index)=>{
    const row=index+2;
    return card.subarray((row*width+136)*3,(row+1)*width*3);
  }));
}
const corner=clockCorner(after.cards[0]);
const record=after.cards.map((card,id)=>{
  const old=before.cards[id];
  const oldHash=digest(old);
  assert.equal(oldHash,baselineProof.cards[id].sha256,`First Shift export ${id}`);
  assert(card.equals(cabinetCard(id).image),`Linked Hours export ${id} matches native source`);
  const changed=bounds(old,card);
  if(id<48) assert(corner.equals(clockCorner(card)),`Vocation emblem clears the clock on card ${id}`);
  if(id<7) assert(changed.count>0,`Established portrait ${id} restored`);
  else if(id<48) assert(changed.bounds && changed.bounds[0]>=104 && changed.bounds[2]<=154,
    `Approved card ${id} may change only in the vocation ornament`);
  else assert.equal(changed.count,0,'House seal remains pixel-identical');
  return {id,firstShift:oldHash,shiftClock:digest(card),changedPixels:changed.count,changedBounds:changed.bounds};
});
assert.equal(new Set(record.map(card=>card.shiftClock)).size,49,'All Hours exports have distinct art');
const report={
  firstShift:{sha256:before.sha256,artBanks:before.banks},
  shiftClock:{sha256:after.sha256,artBanks:after.banks},
  checkedGameExports:record.length,redrawnCardIds:[0,1,2,3,4,5,6],
  preservedSitterIdRange:[7,47],preservedSitterPixels:41*32*40,
  exactHouseSealId:48,
  imageSize:[width,height],
  diffBoundsOrder:['left','top','right','bottom'],
  approvedFaceBounds:[64,0,95,39],
  vocationOrnamentDiffColumnRange:[104,154],
  constantClockCornerBelowMoulding:[136,2,159,23],
  cards:record,
};
mkdirSync(out,{recursive:true});
const ppm=(target,w,h,rgb)=>writeFileSync(target,
  Buffer.concat([Buffer.from(`P6\n${w} ${h}\n255\n`),rgb]));
for(const [folder,images] of [['first-shift',before.cards],['shift-clock',after.cards]]) {
  const target=join(out,folder);
  mkdirSync(target,{recursive:true});
  for(const [id,card] of images.entries()) {
    const name=String(id).padStart(2,'0');
    ppm(join(target,name+'.ppm'),width,height,card);
  }
}
function sheet(name,images,columns,x=0,span=width) {
  const gap=6;
  const w=columns*(span+gap)+gap,h=Math.ceil(images.length/columns)*(height+gap)+gap;
  const rgb=Buffer.alloc(w*h*3);
  images.forEach((image,index)=>{
    const left=(index%columns)*(span+gap)+gap,top=Math.floor(index/columns)*(height+gap)+gap;
    for(let y=0;y<height;y++){
      const from=(y*width+x)*3;
      image.copy(rgb,((top+y)*w+left)*3,from,from+span*3);
    }
  });
  ppm(join(out,name+'.ppm'),w,h,rgb);
}
sheet('admission-before-after',record.slice(0,7).flatMap(({id})=>[before.cards[id],after.cards[id]]),2);
sheet('admission-and-approved-staff',after.cards.slice(0,14),7,59,42);
sheet('all-shift-clock-cards',after.cards,7);
writeFileSync(join(out,'rom-report.json'),JSON.stringify(report,null,2)+'\n');
console.log('Decoded and verified 49 exports per ROM. 41 approved faces and the House seal match pixel for pixel.');
