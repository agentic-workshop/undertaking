// Native 8x8 objects. Two tiles form the traveller. Dots are transparent.
// The brim, a brass clasp, weathered coat tails and a hip holster are
// picked out against the narrow stairs with three visible pens.
const hat = [
  '..111...', '..1221..', '..1221..', '11111111',
  '.121331.', '..1121..', '.122311.', '12221121',
];
const boots = [
  ['12113221','12231121','11222211','1221221.', '1121121.', '1.1.11..', '..1.11..', '.11.111.'],
  ['12113221','12231121','11222211','1221221.', '1121121.', '1.11.11.', '.11..11.', '.11...11'],
  ['12113221','12231121','11222211','1221221.', '.111221.', '..11.11.', '...11.1.', '..111.11'],
];
const dust = [
  ['........','........','.....1..','..2.....','...11...','.......1','........','........'],
  ['........','......1.','........','..11....','.1..2.1.','........','........','........'],
  ['........','........','...2....','....11..','.......1','........','........','........'],
];
const bucket = [
  '...11...', '..1111..', '..1..1..', '.111111.',
  '.122321.', '.121121.', '.111111.', '..1111..'
];

function bits(tile){
  if(tile.length!==8) throw Error('street object height');
  return tile.flatMap(s=>{
    if(!/^[.123]{8}$/.test(s)) throw Error('street object row '+s);
    const p=[...s].map(c=>c==='.'?0:Number(c));
    return [0,1].map(bit=>p.reduce((v,c)=>v*2+((c>>bit)&1),0));
  });
}

export const street = [hat,...boots,...dust,bucket].flatMap(bits);

// The moth in the collar pins is also the House stamp. It appears on the
// backing sheet while the window is being engraved for a new location.
const half = [
  '................',
  '..11......1.....',
  '...221....12..1.',
  '....1231....1112',
  '...1122121...12.',
  '1.1121.122111..2',
  '.211.11111212122',
  '..11211221121333',
  '....122211112122',
  '......1111211.12',
  '.......12212..12',
  '......121.12.11.',
  '......21..1..1.2',
  '......1.....1..1',
  '.....1..........',
  '................',
];
const crest=half.map(row=>row+[...row].reverse().join(''));
export const seal=Array.from({length:8},(_,i)=>{
  const x=i%4*8,y=i<4?0:8;
  return bits(crest.slice(y,y+8).map(row=>row.slice(x,x+8)));
}).flat();
