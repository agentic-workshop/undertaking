// Undertaking. Five OBJ palette slots, one 8×8 sprite per cell, no scene text.
// Run node campaign/crossing.mjs to typeset the adjacent C include.
// For a nearest-neighbour proof pipe --proof to a PPM viewer.
import {writeFileSync} from 'node:fs';

// The fourth entry in each quartet is its sharpest light. Ink zero is always
// transparent, shown here over the same deep aubergine as the loading card.
const grounds = [
  '100810 482039 a04b36 ffd478', // 3  polished timber, coach lamps
  '100810 723748 d08251 ffe2a0', // 4  brass and vellum
  '100810 27304c 267577 87f8c8', // 5  pale fumes, kingfisher quill
  '100810 322844 636485 abc3d4', // 6  blued steel
  '100810 641831 d5384d ffab78', // 7  crimson enamel, sealing wax
];
const colors = grounds.flatMap(row => row.split(' ').map(c =>
  c.match(/../g).map(n => parseInt(n,16) >> 3)));
const palettes = colors.map(([r,g,b]) => r | g<<5 | b<<10);

// Glyphs below are literal pixel marks. A space skips existing ink and
// a dot cuts back through the drawing to the clear ground.
function plate(...rows){
  const inks=Array.from(rows.join(''),Number), pixels=new Uint8Array(80*24);
  if(rows.length!==3 || rows.some(row=>!/^[3-7]{10}$/.test(row))) throw Error('palette map');
  function dot(x,y,v){
    if(x<0 || x>=80 || y<0 || y>=24 || v<0 || v>3) throw Error([x,y,v]);
    pixels[y*80+x]=v;
  }
  function line(v,...xy){
    let x=xy.shift(),y=xy.shift();
    dot(x,y,v);
    while(xy.length){
      const end=xy.shift(),bottom=xy.shift();
      const dx=end-x,dy=bottom-y,n=Math.max(Math.abs(dx),Math.abs(dy));
      for(let i=1;i<=n;i++)dot(Math.round(x+i*dx/n),Math.round(y+i*dy/n),v);
      x=end;y=bottom;
    }
  }
  function box(v,x,y,r,b){
    for(let j=y;j<=b;++j)for(let i=x;i<=r;++i)dot(i,j,v);
  }
  function mark(x,y,...glyph){
    glyph.forEach((row,j)=>Array.from(row,(c,i)=>{
      if(c!==' ')dot(x+i,y+j,'.123'.indexOf(c));
    }));
  }
  return {inks,pixels,dot,line,box,mark};
}

function train(){
  const p=plate('6555555555','3333346644','6666677746');
  const {dot:d,line:l,box:b,mark:s}=p;

  // Smoke winds back against the motion of the train. The darkest band
  // doubles as the reflection along the coach roofs.
  s(13,0,
    '                  12221               121',
    '       11       12311221      211  1223221',
    '    1222211   122111.11211  12222112211.121',
    '  12211112222211.1211111122221111111.111121211',
    ' 12...11..1111..112211..11111.1221..11211111221',
    '11..1111...11.......1...1111...11...11111.11111221',
    '                       111           11    1111111221');
  s(55,0,
    '  111',
    ' 12121.11',
    '121122221211',
    '11.1111211221',
    '...11..112.221',
    '       11  11');
  for(const [x,y] of [[2,5],[9,1],[12,4],[21,1],[26,5],[40,2],[45,5],[59,1],[73,4],[78,1]])d(x,y,2);
  s(5,2,' 2 ','232',' 2 ');
  s(17,3,' 1 ','131',' 1 ');

  // Two compartment coaches. A few blinds are drawn, a traveller is at
  // the last window. Plate underframes have separate wheel sets.
  for(const x of [0,16]){
    l(1,x+2,7,x+13,7);
    s(x,8,
      ' 22222222222222 ',
      '1211111111111121',
      '11.22.22.22.2211',
      '11.33.33.33.3311',
      '11.33.33.33.3311',
      '11.22.22.22.2211',
      '1111111111111111',
      '1222222222222221',
      '1111111111111111',
      '2..1111111111..2',
      '.121..2222..121.',
      '.212........212.',
      '..1..........1..');
  }
  b(1,6,11,7,13);b(2,25,11,26,12);d(20,12,1);d(19,13,1);
  for(const x of [0,16]){
    l(2,x+2,14,x+13,14);l(1,x+4,15,x+12,15);
    for(let i=0;i<3;i++)d(x+4+i*4,15,2);
    d(x+1,9,2);d(x+14,9,2);d(x+1,12,2);d(x+14,12,2);
  }
  l(2,2,16,29,16);l(1,13,17,19,17);

  // Coal tender, driver's cab and whistle.
  s(32,8,'     1  ','  12121 ',' 1121121','22222222','11211121','11111111','11131111','12222221',
    '11111111',' 1.11111',' 121.121',' 212.212','  1...1 ');
  s(40,6,
    ' 1222221','21111112',' 2222222',' 1.21.21',' 1.31.31',' 1.31.31',
    ' 1.21.21',' 1111111',' 1222111',' 1111111','22222222','..11..11');
  s(49,6,'2','2','1');
  s(52,7,' 2 ','232','212');
  // Flared chimney, riveted smokebox and headlight.
  s(63,4,'...11..','.23332.','..112..','..122..','..121..','..232..');
  s(72,3,' 2 ','232',' 2 ');
  s(56,8,' 22 ','2112');
  l(2,48,9,68,9,70,11);
  b(1,48,10,70,15);b(2,48,11,69,11);
  l(2,48,15,69,15);
  for(const x of [51,55,61,67]){
    l(0,x,10,x,14);l(2,x+1,10,x+1,14);d(x+1,11,3);
  }
  for(const x of [50,54,58,62,66])d(x,13,2);
  d(65,11,3);d(65,12,2);
  l(1,35,16,39,16);d(32,16,2);
  for(const x of [1,11,17,27,32,36]){
    s(x,18,'.22.','21.2','2..1','.12.');
  }
  s(68,9,' 21   ','  21  ',' .121 ',' .2323',' .2333',' .1221','  21  ');
  s(72,16,'21    ',' 12   ',' 121  ',' 1212 ',' .12222');
  l(2,40,16,72,16);
  l(1,40,17,72,17);
  d(74,13,3);d(76,13,2);d(78,13,1);
  l(1,68,3,66,4);d(67,3,2);d(67,4,1);
  // Three big drivers and a continuous coupling rod.
  for(const x of [41,49,57]){
    s(x,15,'..222..','.32..21','21.1..2','2..2..2','2.1..12','.2...2.','..222..');
  }
  l(2,44,18,60,19);
  d(44,18,3);d(52,19,3);d(60,19,3);
  s(65,18,'.22..22.','21.221.2','2..12..1','.12..12.');
  // The contact line and a broken rhythm of sleepers.
  l(1,0,22,79,22);
  for(const x of [1,18,32,67,74])l(2,x,22,x+3,22);
  for(let x=2;x<79;x+=5)l(1,x,23,x+1,23);

  return p;
}

function coach(){
  const p=plate('4353465565','4757636666','3444436666');
  const {dot:d,line:l,box:b,mark:s}=p;

  // A four-wheeler on the night road. Gilt luggage rail, two strapped
  // portmanteaux and a foxfire crest over the bowed roof.
  s(5,1,'   11111    ',' 12212121   ',' 12112121  1',' 11111111111');
  s(21,1,'  11111',' 2221221',' 1211121',' 1111111');
  l(1,4,4,7,3,7,5,27,5,27,3,30,4,30,5);
  l(2,5,6,8,5,25,5,29,6);
  for(const x of [6,12,23,28])d(x,5,3);
  s(15,0,'    2   ',' 1 131 1',' 2212122','  12321 ','  21112 ');
  // A passenger behind gold-fringed drapery. The curved lower panels
  // sit on two leaf springs and a folding step.
  b(1,6,7,29,13);
  b(1,9,12,29,16);
  l(2,6,7,29,7);
  s(7,8,'221222121','21.331.12','2.13321.2','2.12221.2',
         '211111112','122222221',' 11121111','  1222111');
  s(16,6,'12222221','21.22.12','21333212','21331212','21311112','21321112',
         '21222212','21111112','21211212','21122112','12222221');
  s(24,8,'221221','211331','211331','211221','211111','222222','111211','12221');
  d(15,9,0);d(15,11,0);d(24,9,0);d(24,11,0);
  d(22,13,3);d(18,8,2);d(16,8,1);d(20,14,3);
  l(1,3,13,6,16,16,17,29,17,40,15);
  l(2,3,14,6,17,10,17);
  l(2,16,18,25,18,30,16,38,16,41,14);
  l(1,18,18,18,20,24,20,24,18);
  l(2,18,20,24,20);d(19,20,3);
  // A pair of warm carriage lamps, with separate finials.
  for(const x of [3,29])s(x,6,' 2 ','212','131','232','232','121',' 2 ');
  l(1,1,12,3,13,6,13);d(1,11,2);

  // The rear wheel is larger. Keep the spokes only half-lit so that
  // the tyre reads as a single ellipse against the broken road.
  s(6,13,'...22222...','..31.1.12..','.21..1..12.','21.1.1.1.12','2...121...2',
         '21112321112','2...121...2','21.1.1.1.12','.21..1..12.','..21.1.12..','...22222...');
  s(28,15,'..12221..','.31.1.12.','21.1.1.12','2..121..2','211232112',
          '2..121..2','21.1.1.12','.21.1.12.','..12221..');

  // High-collared driver in a stovepipe hat. A hanging coat hem, brass
  // buttons and one boot on the projecting footboard.
  s(31,0,'   11111 ','   12111 ','   12111 ','  2222222','    1213 ','    12222',
         '   12132 ','  311211 ',' 21211   ','121212   ','12111    ','111122221',
         '112211112','2221..112',' 11     1');
  s(35,13,'21..11','1111122','22111');
  d(37,5,1);d(36,5,3);d(33,2,2);d(32,6,2);
  l(1,38,12,39,14,41,14);l(2,38,11,39,13);
  l(2,36,8,38,9,42,7);l(1,36,9,38,10,43,8);
  d(40,8,3);d(42,7,3);d(43,7,2);d(36,9,3);
  d(42,8,2);d(39,8,2);d(37,10,1);d(34,1,2);
  // Reins slope towards the bit. A low polished shaft follows the trace.
  l(1,44,8,52,10,64,9,74,8);
  l(2,44,7,52,9,64,8,73,8);
  l(1,36,16,44,16,61,14);l(2,41,15,62,13);

  // The horse is gathering for the next stride. Tail and mane blow
  // back into the traces. Four separate joints and pale fetlocks.
  s(43,9,'       122111','    122322211',' 122211111121','21 1221121 11',' 1122  11','21  121','  11');
  d(47,13,3);
  l(1,57,14,55,18,59,21,60,21);l(2,56,18,59,20);d(61,21,2);
  l(1,65,14,69,17,68,18,65,20);l(2,66,14,70,17,68,19);
  d(65,21,2);d(66,21,3);
  l(2,54,14,53,16,52,17,51,20,47,22);
  l(1,55,14,54,17,52,18,52,20,48,22);
  d(50,21,3);d(46,22,2);
  l(1,67,13,70,16,74,16,77,20);
  l(2,68,13,71,15,74,15,78,20);d(76,18,3);d(79,20,2);
  s(51,9,' 1222211    122211','122332222222222221','122222221222222221',
         '122122211122212221','122112211122212211','111122222211112111',' 121 111111112211',' 11   1111111 11');
  // Silver-edged harness and leather breeching.
  l(1,53,12,56,13,63,13,67,12);l(2,43,15,59,13);
  d(51,14,3);d(61,13,3);d(66,11,3);d(54,16,2);
  d(53,17,2);d(68,14,2);d(70,15,2);d(73,16,2);
  d(51,18,1);d(52,18,2);d(55,17,2);d(71,16,1);
  // A polished collar cuts diagonally across the shoulder. Pick out the
  // ears, white blaze, noseband and the green spark in the eye.
  s(60,1,'         2  2','       112 21','    1221222211','  1222112221221','1211112222111321',
         '  122112221211122','12..12222212111221',' 11222222121.112121','   12222121    1211',
         '   12221221    111','   1121221','    12121','     111');
  l(1,63,8,69,12);l(2,64,8,70,11);d(66,9,3);d(69,12,3);
  d(68,4,3);d(73,5,3);d(74,5,1);d(77,9,2);
  l(1,70,6,73,9,76,9);l(2,71,6,74,8);d(76,8,3);d(78,9,0);
  d(62,5,2);d(64,6,2);d(63,7,1);d(66,6,3);
  l(1,59,8,61,8,64,7,70,7);
  d(64,8,2);d(65,8,3);d(72,6,2);
  l(1,69,8,72,8,75,9);d(74,8,2);d(75,9,3);
  d(72,15,3);d(68,20,2);d(53,18,1);d(63,13,2);
  d(55,14,2);d(54,13,2);d(51,15,2);d(48,14,2);
  // Glints and dust, leaving dark air around the hooves.
  for(const [x,y] of [[0,19],[3,17],[4,21],[18,22],[25,21],[39,20],[42,22],
                       [48,19],[54,22],[62,22],[73,21],[79,12],[2,3],[48,4],[56,2],[63,4]])d(x,y,2);
  for(const [x,y] of [[1,20],[2,22],[14,23],[21,22],[26,23],[37,22],[40,18],
                       [43,20],[49,23],[60,23],[68,22],[76,22]])l(1,x,y,x+2,y);
  s(51,2,' 1 ','232',' 1 ');
  l(2,0,16,2,16);d(5,19,2);d(16,18,3);d(36,19,3);
  return p;
}

function book(){
  const p=plate('6334444555','6334743555','6374443655');
  const {dot:d,line:l,box:b,mark:s}=p;
  // Journal in calfskin with a ribbon marker and gilt edges.
  b(1,11,3,55,18);
  l(2,12,3,14,2,52,2,54,3,55,4,55,18);
  l(3,13,3,15,3);l(3,48,2,52,2,53,3);
  l(1,12,3,10,5,10,19,12,21,54,21,56,20);
  b(2,14,17,55,20);
  l(3,16,17,54,17,55,18);
  l(1,17,19,25,19);l(1,28,19,42,19);l(1,50,19,54,19);
  l(3,17,20,35,20);l(3,41,20,54,20);
  l(1,16,16,54,16);
  s(10,4,
    ' 12212',' 23121',' 21121','111121','222221','121211',
    '121121','121121','121121','222221','121211','121121',
    '121121','121121','121121',' 21221','  1211');
  l(2,17,5,17,14,52,14,52,5,17,5);
  l(2,18,7,20,5);l(2,18,12,20,14);
  l(2,49,5,51,7);l(2,49,14,51,12);
  for(const x of [17,52])for(const y of [5,14])d(x,y,3);
  d(20,9,2);d(20,10,3);d(20,11,2);d(19,10,2);d(21,10,2);
  s(19,17,'2222','2321','2221','2121','2121','21.1','2..1');
  // The back of a thick ivory envelope and the dripped House seal.
  b(0,23,4,48,16);
  b(2,24,4,47,15);
  b(3,25,4,46,14);
  l(1,24,5,35,12,47,5);l(2,25,6,35,13,46,6);
  l(1,24,15,30,10);l(2,25,15,31,10);
  l(1,41,10,47,15);l(2,40,10,46,15);
  l(3,26,14,44,14);l(2,27,5,34,5);
  s(32,8,'33.11.33','31233213','.321122.','12.23.21','12132121','.221122.','31222213','33.11.33');
  // Engraved quill and bottle.
  s(56,0,
    '               2223',
    '            2233321',
    '          22332211 ',
    '        1222112111 ',
    '        232211 12  ',
    '      12221211112  ',
    '     12321111222   ',
    '     222111122     ',
    '   12221211222     ',
    '   121111221       ',
    '  121111221        ',
    '  121112           ',
    '  11122            ',
    '  112              ');
  l(3,58,13,62,9,72,1);
  l(0,63,6,62,7);d(67,7,1);d(64,6,3);d(61,9,3);d(67,6,2);
  l(1,57,16,57,14,60,11);l(2,56,16,59,12);
  d(56,17,3);d(58,13,3);
  s(64,12,
    '  2233322 ','  1111111 ','   21112  ',' 12222221 ','12.1111.21',
    '21.1111.12','23..111.22','21..111.12','12.1111.21',' 12222221 ');
  d(60,20,2);d(61,20,1);
  d(72,18,2);d(69,19,2);d(70,19,3);
  d(76,21,2);d(3,17,2);d(2,4,1);
  s(5,8,' 2 ','232',' 2 ');
  s(75,7,' 2 ','232',' 2 ');
  return p;
}

// CGB stores each scanline low bitplane first, most significant pixel at left.
function pack({pixels}){
  const bytes=[];
  for(let tile=0;tile<30;++tile){
    for(let y=0;y<8;++y){
      let lo=0,hi=0;
      for(let x=0;x<8;++x){
        const v=pixels[(8*Math.floor(tile/10)+y)*80+(tile%10)*8+x];
        lo=2*lo+(v&1);hi=2*hi+(v>>1);
      }
      bytes.push(lo,hi);
    }
  }
  return bytes;
}

const plates={train:train(),book:book(),coach:coach()};
function emit(name,data,step,type='uint8_t'){
  let result='static const '+type+' passage_'+name+'['+data.length+'] = {\n';
  for(let i=0;i<data.length;i+=step)
    result+='    '+data.slice(i,i+step).join(', ')+',\n';
  return result+'};\n';
}
if(process.argv.includes('--proof')){
  const rows=Object.values(plates), height=36*rows.length;
  const rgb=[];
  for(let y=0;y<height;y++)for(let x=0;x<96;x++){
    const p=rows[Math.floor(y/36)],u=x-8,v=y%36-6;
    const cell=(v>>3)*10+(u>>3);
    const code=(u<0||u>=80||v<0||v>=24)?0:(p.inks[cell]-3)*4+p.pixels[v*80+u];
    rgb.push(...colors[code].map(n=>n<<3));
  }
  process.stdout.write('P6\n96 '+height+'\n255\n');
  process.stdout.write(Buffer.from(rgb));
}else{
  let source='/* Drawn in campaign/crossing.mjs. OBJ palettes 3 through 7, RGB555. */\n';
  source+=emit('palettes',palettes,4,'uint16_t');
  for(const [name,p] of Object.entries(plates)){
    source+='\n/* '+name+': 10 by 3 OBJ cells. One 8x8 2bpp tile per line, left to right. */\n';
    source+=emit(name,pack(p),16);
    source+=emit(name+'_inks',p.inks,10);
  }
  writeFileSync(new URL('./crossing.inc',import.meta.url),source);
}
