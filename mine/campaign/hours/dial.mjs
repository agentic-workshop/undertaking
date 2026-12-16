// The brass escutcheon fits on a 3 by 3 tile patch. A closed bow and a pair
// of flyweights support the dial. The numeral drum uses the bottom 8 rows.
import {writeFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';

const casing=[
 '000000001222222100000000',
 '000000123111111221000000',
 '000011211000000112110000',
 '000012100000000001210000',
 '000221000000000000122000',
 '012110000000000000011210',
 '011210000000000000012110',
 '120210000000000000012021',
 '130210000000000000012031',
 '120110000000000000011021',
 '011210000000000000012110',
 '001121000000000000121100',
 '010012100000000001210010',
 '021011210000000012110120',
 '001211122111111221112100',
 '000112211222222112211000',
 '012322222222222222222210',
 '110000000000000000000011',
 '210000000000000000000012',
 '310000000000000000000013',
 '210000000000000000000012',
 '110000000000000000000011',
 '012211111111111111112210',
 '000111111111111111111000',
];

export function shiftFace(quarters) {
  if (casing.some(s=>s.length!==24)) throw Error('Incorrect clock width');
  const pixels=casing.map(s=>[...s].map(Number));
  for(let y=2;y<=13;y++)for(let x=6;x<=17;x++){
    const r=(x-11.5)**2+(y-7.5)**2;
    if(r>33) continue;
    const sector=x>=12 ? (y<8?0:1) : (y>=8?2:3);
    pixels[y][x]=sector<quarters ? 2:0;
  }
  // Twelve o'clock index, tiny hour marks and an ivory spindle.
  const set=(x,y,c)=>{pixels[y][x]=c};
  for(const [x,y] of [[11,2],[11,3],[11,12],[11,13],[6,8],[7,8],[16,8],[17,8]]) set(x,y,1);
  set(11,7,3); set(12,7,3); set(11,8,2); set(12,8,1);
  return pixels;
}

const digits=['75557','26227','71747','71717','55711','74717','74757','71122','75757','75717'];
export const numerals=digits.map(s=>[...s].map(Number));

export function cartridgeArt() {
  const faces=[0,1,2,3,4].map(q=>{
    const source=shiftFace(q), bytes=[];
    for(let y=0;y<24;y+=8)for(let x=0;x<24;x+=8)for(let j=0;j<8;++j)
      for(let b=0;b<2;b++)bytes.push(source[y+j].slice(x,x+8).reduce((n,c)=> n*2+((c>>b)&1),0));
    return bytes;
  });
  // Shifts 0 through 99 use only the central tile below the face.
  const drum=Array.from({length:100},(_,value)=>{
    const tile=faces[0].slice(112,128);
    const digits=String(value);
    for(let i=0;i<digits.length;i++) {
      const left=digits.length===1 ? 3 : 5-4*i;
      numerals[Number(digits[i])].forEach((row,y)=>{
        tile[2+2*y]|=row<<left;
        tile[3+2*y]|=row<<left;
      });
    }
    return tile;
  });
  return '/* Native patterns from hours/dial.mjs. */\n'+
    'static const uint8_t drum_digits[100][16]={\n'+drum.map(r=>'    {'+r.join(',')+'}').join(',\n')+'\n};\n'+
    'static const uint8_t quarters[5][144]={\n'+faces.map(f=>'    {'+f.join(',')+'}').join(',\n')+'\n};\n'+
    'static const uint8_t numerals[10][5]={\n'+numerals.map(r=>'    {'+r.join(',')+'}').join(',\n')+'\n};\n';
}

if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  writeFileSync(process.argv[2],cartridgeArt());
}
